import os
import json
import random
import logging
import webbrowser
from pathlib import Path

from gi.repository import GObject, GLib, Gtk
from gi.repository import Notify
from aptsources.sourceslist import SourcesList
from defer import inline_callbacks

try:
    import gi
    gi.require_version('WebKit2', '4.0')
    from gi.repository import WebKit2 as WebKit
    _WEBKIT_VIEW = WebKit.WebView
except (ImportError, ValueError):
    WebKit = None
    _WEBKIT_VIEW = Gtk.TextView

from ubuntutweak import system
from ubuntutweak import __version__
from ubuntutweak.common.consts import DATA_DIR, IS_TESTING, LANG
from ubuntutweak.common.debug import log_func
from ubuntutweak.common.consts import CONFIG_ROOT
from ubuntutweak.gui.gtk import set_busy, unset_busy
from ubuntutweak.gui.dialogs import ErrorDialog
from ubuntutweak.policykit import PK_ACTION_PACKAGES
from ubuntutweak.policykit.widgets import PolkitAction
from ubuntutweak.utils.package import AptWorker
from ubuntutweak.utils.parser import Parser
from ubuntutweak.utils import ppa
from ubuntutweak.policykit.dbusproxy import proxy

log = logging.getLogger('apps')

CATALOG_DATA_MARKER = '__UTAPP_CATALOG_JSON__'


def load_local_apps_catalog(catalog_dir=None):
    if catalog_dir is None:
        catalog_dir = os.path.join(DATA_DIR, 'utapp')

    with open(os.path.join(catalog_dir, 'applications.json'),
              encoding='utf-8') as stream:
        applications = json.load(stream)
    with open(os.path.join(catalog_dir, 'applicationcategories.json'),
              encoding='utf-8') as stream:
        categories = json.load(stream)

    if not isinstance(applications, dict) or \
            not isinstance(applications.get('objects'), list):
        raise ValueError('applications.json must contain an objects array')
    if not isinstance(categories, dict) or \
            not isinstance(categories.get('objects'), list):
        raise ValueError(
            'applicationcategories.json must contain an objects array')

    category_ids = set()
    for category in categories['objects']:
        if not isinstance(category, dict) or \
                'id' not in category or not category.get('name'):
            raise ValueError('Each application category needs an id and name')
        category_ids.add(str(category['id']))

    normalized_apps = []
    for app in applications['objects']:
        if not isinstance(app, dict) or \
                not app.get('name') or not app.get('package'):
            raise ValueError('Each application needs a name and package')

        category_path = app.get('category')
        if not isinstance(category_path, str):
            raise ValueError('Each application needs a category URL')
        category_parts = category_path.split('/')
        if len(category_parts) <= 4:
            raise ValueError(
                'Application category URLs must include the id at segment 5')
        category_id = category_parts[4]
        if category_id not in category_ids:
            raise ValueError(
                'Application category id %s is not in the category list' %
                category_id)

        normalized_app = dict(app)
        normalized_app['category_id'] = category_id
        normalized_app.setdefault('sources', [])
        normalized_app.setdefault('pub_date', 0)
        normalized_apps.append(normalized_app)

    return {
        'applications': {'objects': normalized_apps},
        'categories': categories,
    }


def build_local_apps_page(catalog_dir=None):
    if catalog_dir is None:
        catalog_dir = os.path.join(DATA_DIR, 'utapp')

    with open(os.path.join(catalog_dir, 'index.html'),
              encoding='utf-8') as stream:
        html = stream.read()
    if html.count(CATALOG_DATA_MARKER) != 1:
        raise ValueError('Local apps page must contain one catalogue marker')

    catalog = load_local_apps_catalog(catalog_dir)
    catalog_json = json.dumps(catalog, ensure_ascii=True, separators=(',', ':'))
    catalog_json = catalog_json.replace('&', '\\u0026').replace(
        '<', '\\u003c').replace('>', '\\u003e')
    html = html.replace(CATALOG_DATA_MARKER, catalog_json)
    return html, Path(catalog_dir).resolve().as_uri() + '/'


def get_package_status(package_name, cache=None):
    if cache is None:
        cache = AptWorker.get_cache()
    if cache is None:
        return False, False

    try:
        package = cache[package_name]
    except (KeyError, TypeError):
        return False, False

    return bool(package.is_installed), package.candidate is not None


class AppsPage(Gtk.ScrolledWindow):
    is_loaded = False

    __gsignals__ = {
        'loaded': (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self, go_back_button, forward_button):
        GObject.GObject.__init__(self)

        self._go_back_button = go_back_button
        self._forward_button = forward_button
        self._load_finished = False
        if WebKit is None:
            self.is_loaded = True
            label = Gtk.Label(
                label=_('The Apps catalog needs WebKitGTK 4.0, '
                        'which is not available on this system.'))
            label.set_line_wrap(True)
            self.add_with_viewport(label)
            self.show_all()
            return

        self._webview = AppsWebView()
        self.add(self._webview)

        self._webview.connect('size-allocate', self.on_size_allocate)
        self._webview.connect('load-changed', self.on_load_status_changed)

        self.show_all()

    @log_func(log)
    def set_web_buttons_active(self, active):
        if WebKit is None:
            self._go_back_button.set_sensitive(False)
            self._forward_button.set_sensitive(False)
            return

        if active:
            self._go_back_handle_id = self._go_back_button.connect('clicked', self.on_go_back_clicked)
            self._forward_handle_id = self._forward_button.connect('clicked', self.on_go_forward_clicked)
        else:
            self._go_back_button.disconnect(self._go_back_handle_id)
            self._forward_button.disconnect(self._forward_handle_id)
        if active and self._load_finished:
            self._go_back_button.set_sensitive(self._webview.can_go_back())
            self._forward_button.set_sensitive(self._webview.can_go_forward())
        else:
            self._go_back_button.set_sensitive(False)
            self._forward_button.set_sensitive(False)

    @log_func(log)
    def on_load_status_changed(self, widget, load_event):
        if load_event == WebKit.LoadEvent.FINISHED:
            self._load_finished = True
            self._go_back_button.set_sensitive(widget.can_go_back())
            self._forward_button.set_sensitive(widget.can_go_forward())
            self.on_size_allocate(widget)
            # TODO enable when it will not crash
            # self._webview.save_cache()
            if self.is_loaded == False:
                self.is_loaded = True
                self.emit('loaded')

    def load(self):
        if WebKit is None:
            return
        try:
            html, base_uri = build_local_apps_page()
        except (OSError, ValueError) as error:
            log.error('Unable to load local apps catalogue: %s', error)
            html = ('<!doctype html><html><body>'
                    '<p>The local application catalogue could not be loaded.</p>'
                    '</body></html>')
            base_uri = None
        self._webview.load_html(html, base_uri)

    @log_func(log)
    def on_go_back_clicked(self, widget):
        self._webview.go_back()

    @log_func(log)
    def on_go_forward_clicked(self, widget):
        self._webview.go_forward()

    def on_size_allocate(self, widget, allocation=None):
        if self._load_finished:
            log.debug("The page size: %dx%d", widget.get_allocation().width, widget.get_allocation().height)
            height = widget.get_allocation().height

            self._webview.execute_script(
                'if (window.UbuntuTweakApps) '
                'window.UbuntuTweakApps.resize(%d);' % (height - 16))

    #        self._webview.execute_script('''
    #                                    var width = %d - $(".sidebar").width() - 17;
    #                                    console.log("the width is: " + width);
    #                                    $(".content").width(width);
    #                                    ''' % width)


class AppsWebView(_WEBKIT_VIEW):
    current_app = None

    (INSTALL_ACTION,
     UNINSTALL_ACTION,
     UPDATE_ACTION,
     INSTALLING_ACTION,
     UNINSTALLING_ACTION,
     UPDATING_ACTION,
     NOT_AVAILABLE_ACTION) = list(range(7))

    action_text_dict = {
        INSTALL_ACTION: _('Install'),
        UNINSTALL_ACTION: _('Uninstall'),
        UPDATE_ACTION: _('Update'),
        INSTALLING_ACTION: _('Installing'),
        UNINSTALLING_ACTION: _('Uninstalling'),
        UPDATING_ACTION: _('Updating'),
        NOT_AVAILABLE_ACTION: _('Not Available')
    }

    def __init__(self):
        GObject.GObject.__init__(self)

        self.current_app = None
        self._load_finished = False
        self.get_settings().set_property('enable-developer-extras', False)

        # TODO enable when it will not crash
        # self.setup_features()
        self.setup_user_agent()

        self.connect('notify::title', self.on_title_changed)
        self.connect('decide-policy', self.on_window)
        self.connect('load-changed', self.on_load_changed)
        self.connect('context-menu', self.on_context_menu)

    def on_load_changed(self, webview, load_event):
        self._load_finished = load_event == WebKit.LoadEvent.FINISHED
        if self._load_finished:
            self.execute_script(
                'if (window.UbuntuTweakApps) '
                'window.UbuntuTweakApps.initialize();')

    def on_context_menu(self, *args):
        return True

    def setup_features(self):
        # The old WebKitGTK session API is not available in WebKit2.
        return None

    def on_session_request_queued(self, session, message):
        message.request_headers.replace('Accept-language', LANG)

    @log_func(log)
    def save_cache(self):
        if hasattr(self, '_cache'):
            self._cache.flush()
            self._cache.dump()

    def setup_user_agent(self):
        user_agent = 'Mozilla/5.0 (X11; Linux %(arch)s) Chrome/%(version)s-%(codename)s' % {'arch': os.uname()[-1],
                          'version': __version__,
                          'codename': system.CODENAME}
        if IS_TESTING:
            user_agent = user_agent + '-beta'
        self.get_settings().set_property('user-agent', user_agent)

    @log_func(log)
    def on_window(self, webview, decision, decision_type):
        if decision_type == WebKit.PolicyDecisionType.NEW_WINDOW_ACTION:
            request = decision.get_navigation_action().get_request()
            webbrowser.open_new_tab(request.get_uri())
            decision.ignore()
            return True
        return False

    def on_title_changed(self, *args):
        if self.get_title() and '::' in self.get_title() and self._load_finished:
            parameters = self.get_title().strip().split('::')
            if hasattr(self, parameters[0]):
                getattr(self, parameters[0])(*parameters[1:])

    def execute_script(self, script):
        self.run_javascript(script, None, self._on_javascript_finished)

    def _on_javascript_finished(self, webview, result):
        try:
            webview.run_javascript_finish(result)
        except Exception as error:
            log.debug('JavaScript request failed: %s', error)

    @log_func(log)
    def initialize_apps(self, *args):
        apps = {
            app['package']: False
            for app in load_local_apps_catalog()['applications']['objects']
        }
        cache = AptWorker.get_cache()
        for package in apps:
            apps[package] = get_package_status(package, cache)[0]

        self.execute_script('''
                            if (window.UbuntuTweakApps) {
                                window.UbuntuTweakApps.setInstalledMap(%s);
                            }''' % json.dumps(apps))

    @log_func(log)
    def update_app(self, pkgname, *args):
        if pkgname != self.current_app:
            self.current_app = pkgname

        is_installed, is_available = get_package_status(pkgname)
        self.execute_script(
            'if (window.UbuntuTweakApps) '
            'window.UbuntuTweakApps.setInstalled(%s, %s);' %
            (json.dumps(pkgname), json.dumps(is_installed)))
        if is_installed:
            self.update_action_button(self.UNINSTALL_ACTION)
        elif is_available:
            self.update_action_button(self.INSTALL_ACTION)
        else:
            self.update_action_button(self.NOT_AVAILABLE_ACTION)

    @log_func(log)
    def do_source_operation(self, enable_str, source_json, *args):
        enable = int(enable_str)
        source = json.loads(source_json)
        distro = source['distro_value']
        log.debug("Enable? %s for source: %s for distro: %s" % (enable, source['name'], distro))

        if ppa.is_ppa(source['url']):
            file_name = '%s-%s' % (ppa.get_source_file_name(source['url']), distro)
        else:
            file_name = source['slug']

        # TODO these kinds of source should never be featured
        if not source['component'] and distro:
            distro = distro + '/'
        elif not source['component'] and not distro:
            distro = './'

        try:
            result = proxy.set_separated_entry(source['url'], distro, source['component'],
                                               source['summary'], enable, file_name)
            log.debug("Enable source: %s result: %s" % (source['name'], result))
            if source['key']:
                proxy.add_apt_key_from_content(source['key'])

            if result == 'enabled':
                notify = Notify.Notification(summary=_('New source has been enabled'),
                                             body=_('"%s" is enabled now, Please click the update button to update %s') % (source['name'], self.current_app))
                notify.set_property('icon-name', 'ubuntu-tweak')
                notify.set_hint_string("x-canonical-append", "true")
                notify.show()

                self.update_action_button(self.UPDATE_ACTION)
        except Exception as e:
            log.error(e)
            self.update_sources()

    @log_func(log)
    @inline_callbacks
    def do_action_for_app(self, pkgname, action_id, *args):
        action_id = int(action_id)

        if action_id == self.INSTALL_ACTION:
            operation = 'install'
            progress_action = self.INSTALLING_ACTION
        elif action_id == self.UNINSTALL_ACTION:
            operation = 'remove'
            progress_action = self.UNINSTALLING_ACTION
        elif action_id == self.UPDATE_ACTION:
            operation = 'install'
            progress_action = self.UPDATING_ACTION
        else:
            return

        self.update_action_button(progress_action, disabled=True)
        try:
            yield PolkitAction(PK_ACTION_PACKAGES).do_authenticate()
            if operation == 'install':
                proxy.install_select_pkgs([pkgname])
            else:
                proxy.remove_select_pkgs([pkgname])
        except Exception as error:
            log.info('Package transaction was not authorized or could not start: %s',
                     error)
            self.update_app(pkgname)
            return

        self._package_action_package = pkgname
        self._package_action_output = []
        GObject.timeout_add(250, self._poll_package_operation)

    def _poll_package_operation(self):
        try:
            result = proxy.get_cmd_pipe()
            if not isinstance(result, (tuple, list)) or len(result) != 2:
                raise RuntimeError('Package transaction status is unavailable')
            output, returncode = result
        except Exception as error:
            log.error('Unable to read package transaction status: %s', error)
            self._finish_package_operation(self._package_action_package, False)
            return False

        if output:
            self._package_action_output.append(str(output))
        if str(returncode) == 'None':
            return True

        success = str(returncode) == '0'
        self._finish_package_operation(
            self._package_action_package, success, str(returncode))
        return False

    def _finish_package_operation(self, pkgname, success, returncode=None):
        try:
            AptWorker.update_apt_cache(init=True)
        except Exception as error:
            log.error('Unable to refresh the package cache: %s', error)
        if not success:
            output = ''.join(self._package_action_output).strip()
            if len(output) > 4000:
                output = _('[Earlier package manager output omitted; showing '
                           'the last 4000 characters.]') + '\n' + output[-4000:]
            details = _('Package manager exit status: %s') % (
                returncode if returncode is not None else _('unavailable'))
            if output:
                details += '\n\n' + _('Package manager output:') + '\n' + output
            log.error('Package transaction failed for %s with status %s: %s',
                      pkgname, returncode,
                      ''.join(self._package_action_output))
            ErrorDialog(
                _('The package operation failed.'),
                message=GLib.markup_escape_text(details)).launch()
        self.update_app(pkgname)

    @log_func(log)
    def update_action_button(self, action_id, disabled=False):
        text = self.action_text_dict[action_id]

        disabled = disabled or action_id == self.NOT_AVAILABLE_ACTION
        self.execute_script(
            'if (window.UbuntuTweakApps) '
            'window.UbuntuTweakApps.setActionButton(%s, %d, %s);' %
            (json.dumps(text), action_id, json.dumps(disabled)))

    @log_func(log)
    def update_sources(self):
        #First hide the item not supported by current distribution
        self.execute_script('''
                var system_codename = "%s";
                var ubuntu_codenames = %s;
                console.log("Updating source for system: " + system_codename + ', codenames: ' + ubuntu_codenames);
                var appController = Utapp.get('router.appController');
                appController.currentApp.sources.forEach(function(source) {
                    var distro_value = '';
                    console.log(source.name + " is filtering codename for: ");
                    source.distros.forEach(function(distro) {
                        var codename = distro.codename;
                        console.log('\t' + codename);
                        if (ubuntu_codenames.contains(codename)){
                            console.log('\t\tThis is ubuntu codename');
                            if (system_codename == codename) {
                                console.log('\t\tCodename match!');
                                distro_value = codename;
                                return false;
                            }
                        } else {
                            console.log("\t\tThis isn't Ubuntu codename!");
                            distro_value = codename;
                            return false;
                        };
                    });
                    if (distro_value == '') {
                        console.log('Set source: ' + source.name + ' to hide');
                        source.set('is_available', false);
                    } else {
                        source.set('distro_value', distro_value);
                    }
                });
                ''' % (system.CODENAME, list(system.UBUNTU_CODENAMES)));

        enabled_list = []

        for source in SourcesList().list:
            if source.type == 'deb' and not source.disabled:
                enabled_list.append(source.uri)

        self.execute_script('''
                var enabled_list = %s;
                $(".source-view").each(function(index) {
                    if (enabled_list.contains($(this).attr('urldata')))
                    {
                        this.checked = true;
                    }
                    console.log(index + ': ' + $(this).attr('urldata'));
                });
                ''' % enabled_list);

    def reset_install_button(self):
        self.update_app(self.current_app)

    @log_func(log)
    def on_update_work_finished(self, transaction, status, kwargs):
        parent = kwargs['parent']
        proxy.update_apt_cache(True)
        if proxy.is_package_upgradable(self.current_app) or \
           (not proxy.is_package_installed(self.current_app) and \
            proxy.is_package_avaiable(self.current_app)):
            worker = AptWorker(self.get_toplevel(),
                               finish_handler=self.on_package_work_finished,
                               data={'parent': self})
            worker.install_packages([self.current_app])
        else:
            unset_busy(parent)
            self.reset_install_button()

    @log_func(log)
    def on_package_work_finished(self, transaction, status, kwargs):
        parent = kwargs['parent']
        AptWorker.update_apt_cache(init=True)
        unset_busy(parent)
        self.reset_install_button()

class CateParser(Parser):
    def __init__(self, path):
        Parser.__init__(self, path, 'slug')

    def get_name(self, key):
        return self.get_by_lang(key, 'name')

    def get_id(self, key):
        return self[key]['id']


class CategoryView(Gtk.TreeView):
    (CATE_ID,
     CATE_NAME,
     CATE_DISPLAY) = list(range(3))

    def __init__(self, path):
        GObject.GObject.__init__(self)

        self.path = path
        self._status = None
        self.parser = None

        self.set_headers_visible(False)
        self.set_rules_hint(True)
        self.model = self._create_model()
        self.set_model(self.model)
        self._add_columns()

    def _create_model(self):
        '''The model is icon, title and the list reference'''
        model = Gtk.TreeStore(GObject.TYPE_INT,
                              GObject.TYPE_STRING,
                              GObject.TYPE_STRING)

        return model

    def _add_columns(self):
        column = Gtk.TreeViewColumn(_('Category'))

        renderer = Gtk.CellRendererText()
        column.pack_start(renderer, True)
        column.set_sort_column_id(self.CATE_NAME)
        column.add_attribute(renderer, 'markup', self.CATE_DISPLAY)
        self.append_column(column)

    def set_status_from_view(self, view):
        self._status = view.get_status()

    def update_cate_model(self):
        self.model.clear()
        self.parser = CateParser(self.path)

        self.pre_update_cate_model()

        iter = self.model.append(None, (0,
                                        'all',
                                        _('All')))

        for slug in self.get_cate_items():
            child_iter = self.model.append(iter)
            id = self.parser.get_id(slug)
            name = self.parser.get_name(slug)
            display = name

            if self._status:
                self._status.load_category_from_parser(self.parser)
                count = self._status.get_cate_unread_count(id)
                if count:
                    display = '<b>%s (%d)</b>' % (name, count)

            log.debug("Insert category model: id: %s"
                    "\tname: %s"
                    "\tdisplay: %s" % (id, name, display))
            self.model.set(child_iter, 
                           self.CATE_ID, id,
                           self.CATE_NAME, name,
                           self.CATE_DISPLAY, display)

    def get_cate_items(self):
        OTHER = 'other'
        keys = list(self.parser.keys())
        keys.sort()
        if OTHER in keys:
            keys.remove(OTHER)
            keys.append(OTHER)
        return keys

    def update_selected_item(self):
        model, iter = self.get_selection().get_selected()

        if iter:
            id = model[iter][self.CATE_ID]
            if id <= 0:
                return True

            name = model[iter][self.CATE_NAME]

            count = self._status.get_cate_unread_count(id)
            if count:
                model[iter][self.CATE_DISPLAY] = '<b>%s (%d)</b>' % (name, count)
            else:
                model[iter][self.CATE_DISPLAY] = name
