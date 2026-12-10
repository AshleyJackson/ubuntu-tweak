import logging
import unittest
from io import StringIO
from unittest.mock import patch

from gi.repository import Gtk
from ubuntutweak.factory import WidgetFactory
from ubuntutweak.settings import compizsettings
from ubuntutweak.tweaks import fonts

class TestConfigSettings(unittest.TestCase):
    def test_widget_factory(self):
        # Normal case
        user_indicator_label, user_menu_switch, reset_button = WidgetFactory.create("Switch",
                                  label='user-indicator',
                                  enable_reset=True,
                                  backend="gsettings",
                                  key='com.canonical.indicator.session.user-show-menu')

        self.assertTrue(isinstance(user_indicator_label, Gtk.Label))
        self.assertTrue(isinstance(user_menu_switch, Gtk.Switch))
        self.assertTrue(isinstance(reset_button, Gtk.Button))

        # No reset case
        user_indicator_label, user_menu_switch = WidgetFactory.create("Switch",
                                  label='user-indicator',
                                  backend="gsettings",
                                  key='com.canonical.indicator.session.user-show-menu')
        self.assertTrue(isinstance(user_indicator_label, Gtk.Label))
        self.assertTrue(isinstance(user_menu_switch, Gtk.Switch))

        # Failed case, no reset
        user_indicator_label, user_menu_switch = WidgetFactory.create("Switch",
                                  label='user-indicator',
                                  backend="gsettings",
                                  key='org.canonical.indicator.session.user-show-menu')
        self.assertFalse(user_indicator_label)
        self.assertFalse(user_menu_switch)

        # Failed case, reset
        user_indicator_label, user_menu_switch, reset_button = WidgetFactory.create("Switch",
                                  label='user-indicator',
                                  enable_reset=True,
                                  backend="gsettings",
                                  key='org.canonical.indicator.session.user-show-menu')

        self.assertFalse(user_indicator_label)
        self.assertFalse(user_menu_switch)
        self.assertFalse(reset_button)

    def test_unavailable_compiz_backend_skips_widget_without_error_log(self):
        stream = StringIO()
        handler = logging.StreamHandler(stream)
        handler.setLevel(logging.ERROR)
        factory_logger = logging.getLogger('factory')
        factory_logger.addHandler(handler)
        original_is_compiz_available = compizsettings.is_compiz_available
        compizsettings.is_compiz_available = lambda: False
        try:
            label, setting, reset = WidgetFactory.create(
                'Switch',
                label='HUD',
                key='unityshell.show_hud',
                backend='compiz',
                enable_reset=True)
        finally:
            compizsettings.is_compiz_available = original_is_compiz_available
            factory_logger.removeHandler(handler)

        self.assertFalse(label)
        self.assertFalse(setting)
        self.assertFalse(reset)
        self.assertEqual('', stream.getvalue())

    def test_missing_compiz_plugin_skips_widget_without_error_log(self):
        stream = StringIO()
        handler = logging.StreamHandler(stream)
        handler.setLevel(logging.ERROR)
        factory_logger = logging.getLogger('factory')
        factory_logger.addHandler(handler)
        original_is_available = compizsettings.CompizPlugin.__dict__[
            'is_available']
        compizsettings.CompizPlugin.is_available = classmethod(
            lambda cls, name, setting: False)
        try:
            label, setting, reset = WidgetFactory.create(
                'Switch',
                label='Unity HUD',
                key='unityshell.show_hud',
                backend='compiz',
                enable_reset=True)
        finally:
            compizsettings.CompizPlugin.is_available = original_is_available
            factory_logger.removeHandler(handler)

        self.assertFalse(label)
        self.assertFalse(setting)
        self.assertFalse(reset)
        self.assertEqual('', stream.getvalue())

    def test_missing_gsettings_schema_skips_widget_without_error_log(self):
        stream = StringIO()
        handler = logging.StreamHandler(stream)
        handler.setLevel(logging.ERROR)
        factory_logger = logging.getLogger('factory')
        factory_logger.addHandler(handler)
        try:
            label, setting, reset = WidgetFactory.create(
                'ComboBox',
                label='Dash size',
                key='com.canonical.Unity.form-factor',
                backend='gsettings',
                enable_reset=True)
        finally:
            factory_logger.removeHandler(handler)

        self.assertFalse(label)
        self.assertFalse(setting)
        self.assertFalse(reset)
        self.assertEqual('', stream.getvalue())

    def test_missing_gsettings_key_skips_widget_without_error_log(self):
        stream = StringIO()
        handler = logging.StreamHandler(stream)
        handler.setLevel(logging.ERROR)
        factory_logger = logging.getLogger('factory')
        factory_logger.addHandler(handler)
        try:
            label, setting, reset = WidgetFactory.create(
                'ComboBox',
                label='Unavailable setting',
                key='com.canonical.indicator.session.missing-key',
                backend='gsettings',
                enable_reset=True)
            label_without_reset, setting_without_reset = WidgetFactory.create(
                'ComboBox',
                label='Unavailable setting',
                key='com.canonical.indicator.session.missing-key',
                backend='gsettings')
        finally:
            factory_logger.removeHandler(handler)

        self.assertFalse(label)
        self.assertFalse(setting)
        self.assertFalse(reset)
        self.assertFalse(label_without_reset)
        self.assertFalse(setting_without_reset)
        self.assertEqual('', stream.getvalue())

    def test_fonts_module_uses_current_interface_font_settings(self):
        requested_keys = []
        requested_options = []

        def create_widget(widget, **kwargs):
            requested_keys.append(kwargs['key'])
            requested_options.append((widget, kwargs))
            return Gtk.Label(), Gtk.Label(), Gtk.Label()

        with patch.object(fonts.WidgetFactory, 'create',
                          side_effect=create_widget):
            fonts.Fonts()

        self.assertIn('org.gnome.desktop.interface.font-hinting',
                      requested_keys)
        self.assertIn('org.gnome.desktop.interface.font-antialiasing',
                      requested_keys)
        self.assertIn('org.gnome.desktop.interface.font-rgba-order',
                      requested_keys)
        self.assertIn('org.gnome.desktop.interface.font-rendering',
                      requested_keys)
        self.assertEqual(
            1, requested_keys.count(
                'org.gnome.desktop.interface.font-rendering'))
        font_rendering = next(
            kwargs for widget, kwargs in requested_options
            if kwargs['key'] == 'org.gnome.desktop.interface.font-rendering')
        self.assertEqual(('automatic', 'manual'), font_rendering['values'])
        titlebar_system_font = (
            'org.gnome.desktop.wm.preferences.titlebar-uses-system-font')
        self.assertIn(titlebar_system_font, requested_keys)
        self.assertEqual(1, requested_keys.count(titlebar_system_font))
        self.assertNotIn(
            'org.gnome.settings-daemon.plugins.xsettings.hinting',
            requested_keys)
        self.assertNotIn(
            'org.gnome.settings-daemon.plugins.xsettings.antialiasing',
            requested_keys)

if __name__ == '__main__':
    unittest.main()
