import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('WebKit2', '4.0')
from gi.repository import Gtk
from defer import Deferred

from ubuntutweak.apps import (
    AppsPage,
    WebKit,
    build_local_apps_page,
    get_package_status,
    load_local_apps_catalog,
)
from ubuntutweak.policykit import PK_ACTION_PACKAGES


class TestLocalAppsCatalog(unittest.TestCase):
    def test_catalog_uses_the_inferred_objects_shape(self):
        catalog = load_local_apps_catalog()

        self.assertGreater(len(catalog['applications']['objects']), 0)
        self.assertGreater(len(catalog['categories']['objects']), 0)
        app = next(
            app for app in catalog['applications']['objects']
            if app['package'] == 'gimp')
        self.assertEqual('gimp', app['package'])
        self.assertEqual('1', app['category_id'])
        self.assertIn('sources', app)
        self.assertIn('pub_date', app)

    def test_catalog_has_over_100_unique_apps_with_local_icons(self):
        catalog = load_local_apps_catalog()
        applications = catalog['applications']['objects']
        catalog_dir = Path(__file__).resolve().parent.parent / \
            'data' / 'utapp'
        packages = [app['package'] for app in applications]

        self.assertGreaterEqual(len(applications), 100)
        self.assertEqual(len(packages), len(set(packages)))
        for app in applications:
            with self.subTest(package=app['package']):
                logo = app['logo']
                self.assertTrue(logo.startswith('icons/'))
                icon_path = (catalog_dir / logo).resolve()
                self.assertIn(catalog_dir.resolve(), icon_path.parents)
                self.assertTrue(icon_path.is_file())

    def test_development_category_includes_the_requested_ide_set(self):
        applications = load_local_apps_catalog()['applications']['objects']
        development = {
            app['package'] for app in applications
            if app['category_id'] == '6'
        }

        self.assertGreaterEqual(len(development), 25)
        self.assertTrue({
            'gnome-builder',
            'eric',
            'lazarus-ide-4.4',
            'spyder',
            'thonny',
            'gambas3-ide',
            'projectcenter.app',
            'mcu8051ide',
            'sasm',
            'supercollider-ide',
            'juce-tools',
            'ktechlab',
            'codeblocks',
            'code',
        }.issubset(development))

    def test_page_embeds_catalog_and_uses_local_assets(self):
        html, base_uri = build_local_apps_page()

        self.assertIn('id="catalog-data"', html)
        self.assertIn('GIMP', html)
        self.assertIn('Graphics', html)
        self.assertTrue(base_uri.startswith('file://'))
        self.assertNotIn('ajax.googleapis.com', html)
        self.assertNotIn('cloud.github.com', html)

    def test_catalog_defaults_optional_sources_and_date(self):
        with tempfile.TemporaryDirectory(prefix='ubuntu-tweak-catalog-') as tmp:
            catalog_dir = Path(tmp)
            (catalog_dir / 'applications.json').write_text(json.dumps({
                'objects': [{
                    'name': 'Sample app',
                    'package': 'sample-app',
                    'category': 'http://ubuntu-tweak.com/categories/1',
                }],
            }), encoding='utf-8')
            (catalog_dir / 'applicationcategories.json').write_text(
                json.dumps({'objects': [{'id': 1, 'name': 'Utilities'}]}),
                encoding='utf-8')

            catalog = load_local_apps_catalog(str(catalog_dir))

        app = catalog['applications']['objects'][0]
        self.assertEqual([], app['sources'])
        self.assertEqual(0, app['pub_date'])

    def test_catalog_rejects_categories_without_an_id_segment(self):
        with tempfile.TemporaryDirectory(prefix='ubuntu-tweak-catalog-') as tmp:
            catalog_dir = Path(tmp)
            (catalog_dir / 'applications.json').write_text(json.dumps({
                'objects': [{
                    'name': 'Sample app',
                    'package': 'sample-app',
                    'category': 'invalid-category',
                }],
            }), encoding='utf-8')
            (catalog_dir / 'applicationcategories.json').write_text(
                json.dumps({'objects': [{'id': 1, 'name': 'Utilities'}]}),
                encoding='utf-8')

            with self.assertRaisesRegex(ValueError, 'category URLs'):
                load_local_apps_catalog(str(catalog_dir))

    def test_package_status_uses_installed_and_candidate_state(self):
        cache = {
            'installed-app': SimpleNamespace(
                is_installed=True, candidate=None),
            'available-app': SimpleNamespace(
                is_installed=False, candidate=object()),
        }

        self.assertEqual(
            (True, False), get_package_status('installed-app', cache))
        self.assertEqual(
            (False, True), get_package_status('available-app', cache))
        self.assertEqual(
            (False, False), get_package_status('missing-app', cache))


@unittest.skipIf(WebKit is None, 'WebKitGTK 4.0 is not available')
class TestLocalAppsPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Gtk.init([])

    def setUp(self):
        self.page = AppsPage(Gtk.Button(), Gtk.Button())
        self.window = Gtk.Window()
        self.window.add(self.page)
        self.window.show_all()

    def tearDown(self):
        self.window.destroy()
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)

    def wait_for(self, predicate, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            while Gtk.events_pending():
                Gtk.main_iteration_do(False)
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def authorized_deferred(self):
        deferred = Deferred()
        deferred.callback(None)
        return deferred

    def test_local_page_renders_and_uses_package_action_bridge(self):
        webview = self.page._webview
        poll_callbacks = []

        def schedule_poll(interval, callback):
            poll_callbacks.append(callback)
            return 1

        with patch('ubuntutweak.apps.AptWorker') as apt_worker, \
                patch('ubuntutweak.apps.proxy') as package_proxy, \
                patch('ubuntutweak.apps.PolkitAction') as polkit_action, \
                patch('ubuntutweak.apps.GObject.timeout_add',
                      side_effect=schedule_poll):
            package_cache = {
                package: SimpleNamespace(
                    is_installed=False, candidate=object())
                for package in ('gimp', 'inkscape', 'vlc', 'thunderbird')
            }
            apt_worker.get_cache.return_value = package_cache
            polkit_action.return_value.do_authenticate.return_value = \
                self.authorized_deferred()
            self.page.load()

            self.assertTrue(
                self.wait_for(lambda: self.page.is_loaded),
                'local Apps page did not finish loading')
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'initialize_apps::')),
                'local page did not announce its package list')
            self.assertTrue(apt_worker.get_cache.called)

            expected_app_count = len(
                load_local_apps_catalog()['applications']['objects'])
            webview.execute_script("""
                Array.from(document.querySelectorAll('.category-button'))
                    .find(function (button) {
                        return button.textContent === 'All Apps';
                    }).click();
                window.__iconCheckTimer = window.setInterval(function () {
                    var images = Array.from(
                        document.querySelectorAll('.app-card img'));
                    if (images.length && images.every(function (image) {
                        return image.complete;
                    })) {
                        window.clearInterval(window.__iconCheckTimer);
                        var failed = images.filter(function (image) {
                            return image.naturalWidth === 0 ||
                                !image.getAttribute('src').startsWith('icons/');
                        }).length;
                        document.title = 'catalog-icons::' + images.length +
                            '::' + failed;
                    }
                }, 20);
            """)
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'catalog-icons::')),
                'bundled app icons did not finish loading')
            _, image_count, failed_icons = webview.get_title().split('::')
            self.assertEqual(expected_app_count, int(image_count))
            self.assertEqual(0, int(failed_icons))

            webview.execute_script(
                "document.title = 'app-count::' + "
                "document.querySelectorAll('.app-card').length;")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'app-count::')),
                'local JavaScript did not render app cards')
            self.assertGreater(int(webview.get_title().split('::')[1]), 0)

            webview.execute_script(
                "window.UbuntuTweakApps.selectAppByPackage('vlc');")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'update_app::vlc::')),
                'selecting an app did not reach the GTK host')

            webview.execute_script(
                "document.querySelector('.install-button').click();")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'do_action_for_app::vlc::0::')),
                'install button did not reach the GTK host')
            self.assertTrue(
                self.wait_for(lambda: package_proxy.install_select_pkgs.called),
                'GTK host did not request the selected package')
            package_proxy.install_select_pkgs.assert_called_once_with(['vlc'])
            polkit_action.assert_called_once_with(PK_ACTION_PACKAGES)
            self.assertTrue(webview.get_sensitive())
            self.assertTrue(self.page.get_sensitive())

            package_cache['vlc'].is_installed = True
            package_proxy.get_cmd_pipe.return_value = ('Installed vlc', '0')
            self.assertFalse(poll_callbacks[-1]())
            apt_worker.update_apt_cache.assert_called_once_with(init=True)
            webview.execute_script(
                "document.title = 'package-state::' + "
                "document.querySelector('.install-button').textContent + "
                "'::' + document.querySelector('.install-button').dataset.actionId;")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'package-state::Uninstall::1')),
                'completed install did not refresh the package state')

    def test_package_failure_dialog_includes_escaped_output_and_status(self):
        webview = self.page._webview
        webview._package_action_output = [
            'E: Could not install <sample> & its dependency'
        ]
        with patch('ubuntutweak.apps.AptWorker.update_apt_cache'), \
                patch('ubuntutweak.apps.ErrorDialog') as error_dialog, \
                patch('ubuntutweak.apps.AppsWebView.update_app'):
            webview._finish_package_operation('sample', False, '100')

        error_dialog.assert_called_once()
        self.assertEqual(
            'Package manager exit status: 100\n\n'
            'Package manager output:\n'
            'E: Could not install &lt;sample&gt; &amp; its dependency',
            error_dialog.call_args.kwargs['message'])

    def test_package_failure_dialog_limits_long_output(self):
        webview = self.page._webview
        webview._package_action_output = ['x' * 5000]
        with patch('ubuntutweak.apps.AptWorker.update_apt_cache'), \
                patch('ubuntutweak.apps.ErrorDialog') as error_dialog, \
                patch('ubuntutweak.apps.AppsWebView.update_app'):
            webview._finish_package_operation('sample', False, '100')

        message = error_dialog.call_args.kwargs['message']
        self.assertIn('Earlier package manager output omitted', message)
        self.assertLessEqual(len(message), 4300)

    def test_uninstall_button_uses_privileged_package_backend(self):
        webview = self.page._webview
        poll_callbacks = []

        def schedule_poll(interval, callback):
            poll_callbacks.append(callback)
            return 1

        with patch('ubuntutweak.apps.AptWorker') as apt_worker, \
                patch('ubuntutweak.apps.proxy') as package_proxy, \
                patch('ubuntutweak.apps.PolkitAction') as polkit_action, \
                patch('ubuntutweak.apps.GObject.timeout_add',
                      side_effect=schedule_poll):
            package_cache = {
                package: SimpleNamespace(
                    is_installed=package == 'vlc', candidate=object())
                for package in ('gimp', 'inkscape', 'vlc', 'thunderbird')
            }
            apt_worker.get_cache.return_value = package_cache
            polkit_action.return_value.do_authenticate.return_value = \
                self.authorized_deferred()
            self.page.load()

            self.assertTrue(
                self.wait_for(lambda: self.page.is_loaded),
                'local Apps page did not finish loading')
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'initialize_apps::')),
                'local page did not announce its package list')

            webview.execute_script(
                "window.UbuntuTweakApps.selectAppByPackage('vlc');")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'update_app::vlc::')),
                'selecting an app did not reach the GTK host')
            webview.execute_script(
                "document.title = 'action-state::' + "
                "document.querySelector('.install-button').textContent + "
                "'::' + document.querySelector('.install-button').dataset.actionId;")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'action-state::Uninstall::1')),
                'installed package did not show an Uninstall action')

            webview.execute_script(
                "document.querySelector('.install-button').click();")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'do_action_for_app::vlc::1::')),
                'uninstall button did not reach the GTK host')
            self.assertTrue(
                self.wait_for(lambda: package_proxy.remove_select_pkgs.called),
                'GTK host did not request the selected package removal')
            package_proxy.remove_select_pkgs.assert_called_once_with(['vlc'])
            polkit_action.assert_called_once_with(PK_ACTION_PACKAGES)
            self.assertTrue(webview.get_sensitive())
            self.assertTrue(self.page.get_sensitive())

            package_cache['vlc'].is_installed = False
            package_proxy.get_cmd_pipe.return_value = ('Removed vlc', '0')
            self.assertFalse(poll_callbacks[-1]())
            apt_worker.update_apt_cache.assert_called_once_with(init=True)
            webview.execute_script(
                "document.title = 'package-state::' + "
                "document.querySelector('.install-button').textContent + "
                "'::' + document.querySelector('.install-button').dataset.actionId;")
            self.assertTrue(
                self.wait_for(lambda: webview.get_title().startswith(
                    'package-state::Install::0')),
                'completed uninstall did not refresh the package state')
