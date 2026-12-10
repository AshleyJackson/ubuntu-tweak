import unittest
from types import SimpleNamespace
from unittest.mock import patch

from gi.repository import Gtk

from ubuntutweak.factory import WidgetFactory
from ubuntutweak.gui.containers import GridPack
from ubuntutweak.modules import TweakModule
from ubuntutweak.settings.compizsettings import CompizPlugin
from ubuntutweak.settings.gsettings import (
    GSetting,
    GSettingKeyUnavailable,
)
from ubuntutweak.tweaks import (
    icons,
    lovewallpaperhd,
    misc,
    nautilus,
    theme,
    window,
)
from ubuntutweak.tweaks import session, unity


class TestGSettingsAvailability(unittest.TestCase):
    def test_checks_schema_and_key_availability(self):
        self.assertTrue(GSetting.is_available(
            'com.canonical.indicator.session.user-show-menu'))
        self.assertFalse(GSetting.is_available(
            'com.canonical.indicator.session.unknown-key'))
        self.assertFalse(GSetting.is_available(
            'org.example.missing.schema.key'))

    def test_direct_setting_rejects_unknown_key(self):
        with self.assertRaises(GSettingKeyUnavailable):
            GSetting('com.canonical.indicator.session.unknown-key')

    def test_false_default_is_preserved(self):
        setting = GSetting(
            'com.canonical.indicator.session.user-show-menu',
            default=False,
            type=bool)

        self.assertIs(setting.get_schema_value(), False)

    def test_factory_skips_missing_checkbutton_key(self):
        widget = WidgetFactory.create(
            'CheckButton',
            label='Unavailable option',
            key='com.canonical.indicator.session.unknown-key',
            backend='gsettings')
        widgets_with_reset = WidgetFactory.create(
            'CheckButton',
            label='Unavailable option',
            key='com.canonical.indicator.session.unknown-key',
            backend='gsettings',
            enable_reset=True)

        self.assertIsNone(widget)
        self.assertEqual((None, None), widgets_with_reset)

    def test_factory_keeps_available_checkbutton_key(self):
        widget = WidgetFactory.create(
            'CheckButton',
            label='User menu',
            key='com.canonical.indicator.session.user-show-menu',
            backend='gsettings')

        self.assertIsInstance(widget, Gtk.CheckButton)
        self.assertEqual('user-show-menu', widget.get_setting().key)
        setting = widget.get_setting()
        original = setting.get_value()
        try:
            widget.set_active(not original)
            self.assertIs(setting.get_value(), not original)
            widget.set_active(original)
            self.assertIs(setting.get_value(), original)
        finally:
            widget.destroy()

    def test_disable_printing_setting_can_be_toggled(self):
        key = 'org.gnome.desktop.lockdown.disable-printing'
        self.assertTrue(GSetting.is_available(key))

        widget = WidgetFactory.create(
            'CheckButton', label='Disable printing',
            key=key, backend='gsettings')
        setting = widget.get_setting()
        original_value = setting.get_value()
        try:
            widget.set_active(not original_value)
            self.assertIs(setting.get_value(), not original_value)
        finally:
            widget.set_active(original_value)
            widget.destroy()


class TestCurrentSchemaFallbacks(unittest.TestCase):
    def test_session_is_active_when_modern_lock_screen_setting_exists(self):
        with patch.object(session.os.path, 'exists', return_value=False), \
             patch.object(GSetting, 'is_available', return_value=True):
            self.assertTrue(session.Session.is_active())

    def test_session_is_inactive_without_its_package_or_settings(self):
        with patch.object(session.os.path, 'exists', return_value=False), \
             patch.object(GSetting, 'is_available', return_value=False):
            self.assertFalse(session.Session.is_active())

    def test_unity_panel_is_inactive_without_unity_settings(self):
        with patch.object(TweakModule, 'is_active', return_value=True), \
             patch.object(CompizPlugin, 'is_available', return_value=False), \
             patch.object(GSetting, 'is_available', return_value=False):
            self.assertFalse(unity.Unity.is_active())

    def test_unity_panel_remains_active_when_compiz_unity_exists(self):
        with patch.object(TweakModule, 'is_active', return_value=True), \
             patch.object(CompizPlugin, 'is_available', return_value=True), \
             patch.object(GSetting, 'is_available', return_value=False):
            self.assertTrue(unity.Unity.is_active())

    def test_unity_panel_remains_active_with_unity_gsettings(self):
        unity_key = 'com.canonical.Unity.form-factor'
        with patch.object(TweakModule, 'is_active', return_value=True), \
             patch.object(CompizPlugin, 'is_available', return_value=False), \
             patch.object(
                 GSetting, 'is_available',
                 side_effect=lambda key: key == unity_key):
            self.assertTrue(unity.Unity.is_active())

    def test_misc_prefers_current_overlay_scrolling_setting(self):
        overlay_key = 'org.gnome.desktop.interface.overlay-scrolling'
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == overlay_key):
            option = misc.get_overlay_scrollbar_option()

        self.assertEqual('Switch', option['widget'])
        self.assertEqual(overlay_key, option['key'])

    def test_misc_keeps_legacy_unity_scrollbar_setting_when_present(self):
        scrollbar_key = 'com.canonical.desktop.interface.scrollbar-mode'
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == scrollbar_key):
            option = misc.get_overlay_scrollbar_option()

        self.assertEqual('ComboBox', option['widget'])
        self.assertEqual(scrollbar_key, option['key'])
        self.assertEqual(
            ('normal', 'overlay-auto', 'overlay-pointer', 'overlay-touch'),
            tuple(option['values']))

    def test_nautilus_uses_recursive_search_enum_with_valid_values(self):
        new_key = 'org.gnome.nautilus.preferences.recursive-search'
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == new_key):
            option = nautilus.get_recursive_search_option()

        self.assertEqual('ComboBox', option['widget'])
        self.assertEqual(new_key, option['key'])
        self.assertEqual(('local-only', 'always', 'never'), option['values'])
        self.assertEqual(
            ('Local folders only', 'All folders', 'Current folder only'),
            option['texts'])

    def test_nautilus_retains_legacy_interactive_search_fallback(self):
        legacy_key = (
            'org.gnome.nautilus.preferences.enable-interactive-search')
        with patch.object(GSetting, 'is_available', return_value=False):
            option = nautilus.get_recursive_search_option()

        self.assertEqual('Switch', option['widget'])
        self.assertEqual(legacy_key, option['key'])
        self.assertTrue(option['reverse'])

    def test_nautilus_uses_current_zoom_enum_with_valid_values(self):
        zoom_key = 'org.gnome.nautilus.icon-view.default-zoom-level'
        enum_values = ('small', 'small-plus', 'medium', 'large', 'extra-large')

        class FakeVariant:
            def __init__(self, value):
                self.value = value

            def unpack(self):
                return self.value

        class FakeRange:
            def get_child_value(self, index):
                return FakeVariant(
                    'enum' if index == 0 else list(enum_values))

        class FakeSchemaKey:
            def get_range(self):
                return FakeRange()

        class FakeSchema:
            def get_key(self, key):
                self.key = key
                return FakeSchemaKey()

        class FakeSchemaSource:
            def lookup(self, schema_id, recursive):
                self.lookup_args = schema_id, recursive
                return FakeSchema()

        schema_source = FakeSchemaSource()
        fake_gio = SimpleNamespace(
            SettingsSchemaSource=SimpleNamespace(
                get_default=lambda: schema_source))
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == zoom_key), \
             patch.object(nautilus, 'Gio', fake_gio):
            option = nautilus.get_thumbnail_zoom_option()

        self.assertEqual('ComboBox', option['widget'])
        self.assertEqual(zoom_key, option['key'])
        self.assertEqual(enum_values, option['values'])
        self.assertEqual(
            ('Small', 'Small Plus', 'Medium', 'Large', 'Extra Large'),
            option['texts'])
        self.assertEqual(
            ('org.gnome.nautilus.icon-view', True),
            schema_source.lookup_args)

    def test_nautilus_keeps_legacy_pixel_zoom_fallback(self):
        with patch.object(GSetting, 'is_available', return_value=False):
            option = nautilus.get_thumbnail_zoom_option()

        self.assertEqual('Scale', option['widget'])
        self.assertEqual(
            'org.gnome.nautilus.icon-view.thumbnail-size',
            option['key'])

    def test_nautilus_constructor_uses_current_keys(self):
        recursive_key = 'org.gnome.nautilus.preferences.recursive-search'
        zoom_key = 'org.gnome.nautilus.icon-view.default-zoom-level'
        requested = []

        def record_widget(widget, **kwargs):
            requested.append((widget, kwargs.get('key')))
            return None

        zoom_option = {
            'widget': 'ComboBox',
            'label': 'Default icon zoom level:',
            'key': zoom_key,
            'texts': ('Small', 'Large'),
            'values': ('small', 'large'),
        }
        recursive_option = {
            'widget': 'ComboBox',
            'label': 'Recursive search:',
            'key': recursive_key,
            'texts': ('Local folders only', 'All folders',
                      'Current folder only'),
            'values': ('local-only', 'always', 'never'),
        }
        with patch.object(
                nautilus, 'get_recursive_search_option',
                return_value=recursive_option), \
             patch.object(nautilus, 'get_thumbnail_zoom_option',
                          return_value=zoom_option), \
             patch.object(nautilus.WidgetFactory, 'create',
                          side_effect=record_widget):
            page = nautilus.Nautilus()
        try:
            self.assertIn(('ComboBox', recursive_key), requested)
            self.assertIn(('ComboBox', zoom_key), requested)
            self.assertNotIn(
                ('Switch',
                 'org.gnome.nautilus.preferences.enable-interactive-search'),
                requested)
        finally:
            page.destroy()

    def test_misc_constructor_uses_current_overlay_key(self):
        overlay_key = 'org.gnome.desktop.interface.overlay-scrolling'
        requested = []

        def record_widget(widget, **kwargs):
            requested.append((widget, kwargs.get('key')))
            if kwargs.get('key') == overlay_key:
                return None, None
            return None

        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == overlay_key), \
             patch.object(misc.WidgetFactory, 'create',
                          side_effect=record_widget), \
             patch.object(misc.Misc, 'set_the_natural_status'):
            page = misc.Misc()
        try:
            self.assertIn(('Switch', overlay_key), requested)
            self.assertNotIn(
                ('ComboBox',
                 'com.canonical.desktop.interface.scrollbar-mode'),
                requested)
        finally:
            page.destroy()

    def test_window_prefers_wm_preferences_when_shell_override_is_absent(self):
        wm_key = 'org.gnome.desktop.wm.preferences.button-layout'
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == wm_key):
            backend, key = window.get_button_layout_setting(
                'gnome-shell', 'noble')

        self.assertEqual(('gsettings', wm_key), (backend, key))

    def test_window_keeps_shell_override_when_available(self):
        shell_key = 'org.gnome.shell.overrides.button-layout'
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == shell_key):
            backend, key = window.get_button_layout_setting(
                'gnome-shell', 'trusty')

        self.assertEqual(('gsettings', shell_key), (backend, key))

    def test_window_keeps_precise_gconf_setting(self):
        backend, key = window.get_button_layout_setting('ubuntu', 'precise')

        self.assertEqual(
            ('gconf', '/apps/metacity/general/button_layout'),
            (backend, key))

    def test_window_theme_is_hidden_when_upstream_marks_it_ignored(self):
        self.assertEqual((None, None),
                         theme.get_window_theme_setting('noble'))

        requested = []

        def record_widget(widget, **kwargs):
            requested.append(kwargs.get('key'))
            return [None, None, None]

        with patch.object(theme.system, 'CODENAME', 'noble'), \
             patch.object(theme.theme, 'get_valid_themes', return_value=[]), \
             patch.object(theme.theme, 'get_valid_icon_themes', return_value=[]), \
             patch.object(theme.theme, 'get_valid_cursor_themes', return_value=[]), \
             patch.object(theme.theme, 'get_valid_window_themes', return_value=[]), \
             patch.object(theme.WidgetFactory, 'create',
                          side_effect=record_widget):
            page = theme.Theme()
        try:
            self.assertNotIn(
                'org.gnome.desktop.wm.preferences.theme', requested)
        finally:
            page.destroy()

    def test_window_theme_keeps_supported_legacy_backends(self):
        self.assertEqual(
            ('gconf', '/apps/metacity/general/theme'),
            theme.get_window_theme_setting('precise'))
        self.assertEqual(
            ('gsettings', 'org.gnome.desktop.wm.preferences.theme'),
            theme.get_window_theme_setting('trusty'))

    def test_desktop_icons_use_ding_settings_when_available(self):
        ding_keys = {
            'org.gnome.shell.extensions.ding.show-home',
            'org.gnome.shell.extensions.ding.show-trash',
            'org.gnome.shell.extensions.ding.show-volumes',
            'org.gnome.shell.extensions.ding.show-network-volumes',
        }
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key in ding_keys):
            settings = icons.get_desktop_icon_settings()

        self.assertEqual(
            ding_keys,
            {item['visible_key'] for item in settings})
        self.assertTrue(all('name_key' not in item for item in settings))

    def test_desktop_icons_fall_back_to_legacy_keys(self):
        legacy_key = 'org.gnome.nautilus.desktop.home-icon-visible'
        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key == legacy_key):
            settings = icons.get_desktop_icon_settings()

        self.assertEqual([legacy_key],
                         [item['visible_key'] for item in settings])

    def test_icons_constructor_uses_ding_toggles_without_legacy_master(self):
        ding_keys = {
            'org.gnome.shell.extensions.ding.show-home',
            'org.gnome.shell.extensions.ding.show-trash',
            'org.gnome.shell.extensions.ding.show-volumes',
            'org.gnome.shell.extensions.ding.show-network-volumes',
        }
        requested = []

        def create_checkbutton(widget, **kwargs):
            requested.append(kwargs.get('key'))
            return Gtk.CheckButton(label=kwargs.get('label'))

        with patch.object(
                GSetting, 'is_available',
                side_effect=lambda key: key in ding_keys), \
             patch.object(icons.WidgetFactory, 'create',
                          side_effect=create_checkbutton):
            page = icons.Icons()
        try:
            self.assertEqual(ding_keys, set(requested))
            self.assertNotIn(
                'org.gnome.desktop.background.show-desktop-icons',
                requested)
        finally:
            page.destroy()

    def test_icons_constructor_handles_missing_desktop_settings(self):
        with patch.object(GSetting, 'is_available', return_value=False):
            page = icons.Icons()
        try:
            children = page.inner_vbox.get_children()
            self.assertEqual(1, len(children))
            labels = [child for child in children[0].get_children()
                      if isinstance(child, Gtk.Label)]
            self.assertEqual(1, len(labels))
            self.assertIn('unavailable', labels[0].get_text())
        finally:
            page.destroy()

    def test_window_shows_message_if_no_button_layout_setting_exists(self):
        with patch.object(window.Window, 'config', None):
            page = window.Window()
        try:
            children = page.inner_vbox.get_children()
            self.assertEqual(1, len(children))
            self.assertIn('settings are unavailable',
                          children[0].get_text())
        finally:
            page.destroy()

    def test_window_exposes_all_current_titlebar_actions(self):
        requested = []

        def record_widget(widget, **kwargs):
            key = kwargs.get('key')
            if key in (
                    'org.gnome.desktop.wm.preferences.action-double-click-titlebar',
                    'org.gnome.desktop.wm.preferences.action-middle-click-titlebar',
                    'org.gnome.desktop.wm.preferences.action-right-click-titlebar'):
                requested.append((key, tuple(kwargs['values'])))
            return None

        config = SimpleNamespace(get_value=lambda: 'close,minimize,maximize:')
        with patch.object(window.Window, 'config', config), \
             patch.object(window.WidgetFactory, 'create',
                          side_effect=record_widget):
            page = window.Window()
        try:
            self.assertEqual(3, len(requested))
            for key, values in requested:
                self.assertEqual(
                    tuple(window.Window.titlebar_action_values), values, key)
            self.assertIn('toggle-maximize-horizontally',
                          requested[0][1])
            self.assertIn('toggle-maximize-vertically',
                          requested[0][1])
        finally:
            page.destroy()

    def test_gridpack_ignores_unavailable_rows(self):
        grid = GridPack((None, None), None, [None, None, None])
        try:
            self.assertEqual([], grid._items)
        finally:
            grid.destroy()


class TestWallpaperUriCompatibility(unittest.TestCase):
    def _set_wallpaper(self, dark_key_available):
        written_settings = []
        uri = 'file:///tmp/ubuntu-tweak-wallpaper.jpg'
        light_key = 'org.gnome.desktop.background.picture-uri'
        dark_key = 'org.gnome.desktop.background.picture-uri-dark'

        class FakeGSetting:
            @classmethod
            def is_available(cls, key):
                return key == light_key or (
                    key == dark_key and dark_key_available)

            def __init__(self, key):
                self.key = key

            def set_value(self, value):
                written_settings.append((self.key, value))

        notification = SimpleNamespace(show=lambda: None)
        fake_notify = SimpleNamespace(
            Notification=SimpleNamespace(
                new=lambda *args: notification))
        fake_glib = SimpleNamespace(
            filename_to_uri=lambda path, hostname: uri)
        downloader = SimpleNamespace(
            get_downloaded_file=lambda: '/tmp/downloaded-wallpaper.jpg')
        module = SimpleNamespace(
            wallpaper_path='/tmp/ubuntu-tweak-wallpaper.jpg',
            __title__='Wallpaper')

        with patch.object(lovewallpaperhd, 'GSetting', FakeGSetting), \
             patch.object(lovewallpaperhd, 'GLib', fake_glib), \
             patch.object(lovewallpaperhd, 'Notify', fake_notify), \
             patch.object(lovewallpaperhd.os, 'rename') as rename:
            lovewallpaperhd.LovewallpaperHD.on_wallpaper_downloaded(
                module, downloader)

        rename.assert_called_once_with(
            '/tmp/downloaded-wallpaper.jpg',
            '/tmp/ubuntu-tweak-wallpaper.jpg')
        return written_settings

    def test_updates_light_and_dark_wallpapers_when_supported(self):
        self.assertEqual(
            [
                ('org.gnome.desktop.background.picture-uri',
                 'file:///tmp/ubuntu-tweak-wallpaper.jpg'),
                ('org.gnome.desktop.background.picture-uri-dark',
                 'file:///tmp/ubuntu-tweak-wallpaper.jpg'),
            ],
            self._set_wallpaper(dark_key_available=True))

    def test_keeps_light_wallpaper_fallback_on_older_schemas(self):
        self.assertEqual(
            [
                ('org.gnome.desktop.background.picture-uri',
                 'file:///tmp/ubuntu-tweak-wallpaper.jpg'),
            ],
            self._set_wallpaper(dark_key_available=False))
