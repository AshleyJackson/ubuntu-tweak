import unittest
from unittest.mock import patch

from gi.repository import Gtk

from ubuntutweak.tweaks import icons


class TestIcons(unittest.TestCase):
    def test_missing_desktop_icon_switch_skips_switch_callbacks(self):
        def create_widget(widget, **kwargs):
            if widget == 'Switch':
                return None, None
            return Gtk.CheckButton(label=kwargs.get('label'))

        with patch.object(icons.WidgetFactory, 'create',
                          side_effect=create_widget), \
                patch.object(icons, 'DesktopIcon',
                             side_effect=lambda item: Gtk.Label()), \
                patch.object(icons.Icons, 'on_show_button_changed') as update:
            page = icons.Icons()

        self.assertIsInstance(page, icons.Icons)
        self.assertTrue(page.inner_vbox.get_children())
        update.assert_not_called()

    def test_available_desktop_icon_switch_still_initializes_controls(self):
        switch = Gtk.Switch()

        def create_widget(widget, **kwargs):
            if widget == 'Switch':
                return Gtk.Label(), switch
            return Gtk.CheckButton(label=kwargs.get('label'))

        with patch.object(icons.WidgetFactory, 'create',
                          side_effect=create_widget), \
                patch.object(icons, 'DesktopIcon',
                             side_effect=lambda item: Gtk.Label()), \
                patch.object(icons.Icons, 'on_show_button_changed') as update:
            page = icons.Icons()

        self.assertIsInstance(page, icons.Icons)
        update.assert_called_once()
        self.assertIs(update.call_args.args[0], switch)
