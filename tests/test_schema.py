import os
import tempfile
import unittest
from unittest.mock import patch

from ubuntutweak.settings import common
from ubuntutweak.settings.gsettings import Schema
from ubuntutweak.settings.gconfsettings import GconfSetting

class TestSchema(unittest.TestCase):
    def setUp(self):
        self.interface_schema = 'org.gnome.desktop.interface'
        self.gtk_theme_key = 'gtk-theme'

        self.light_theme = '/apps/metacity/general/button_layout'
        self.title_font = '/apps/metacity/general/titlebar_font'

    def test_schema(self):
        self.assertEqual('Ambiance', Schema.load_schema(self.interface_schema, self.gtk_theme_key))
        old_override = GconfSetting.schema_override
        GconfSetting.schema_override = {
            self.light_theme: 'close,minimize,maximize:',
            self.title_font: 'Ubuntu Bold 11',
        }
        try:
            light_theme_setting = GconfSetting(self.light_theme)
            self.assertEqual(
                'close,minimize,maximize:',
                light_theme_setting.get_schema_value())
            self.assertEqual(
                'Ubuntu Bold 11',
                GconfSetting(self.title_font).get_schema_value())
        finally:
            GconfSetting.schema_override = old_override

    def test_override_accepts_percent_in_gvariant_values(self):
        content = (
            "[org.gnome.Epiphany]\n"
            "search-engine-providers = [{'url': <'https://example.invalid/?q=%s'>}]\n"
            "[org.gnome.desktop.sound]\n"
            "theme-name = 'Yaru'\n")
        with tempfile.TemporaryDirectory() as directory:
            override = os.path.join(directory, 'test.gschema.override')
            with open(override, 'w', encoding='utf-8') as stream:
                stream.write(content)
            old_overrides = Schema.cached_override
            Schema.cached_override = {}
            try:
                with patch.object(common.glob, 'glob', return_value=[override]), \
                     patch.object(common.log, 'error') as log_error:
                    Schema.load_override()
                self.assertEqual(
                    "[{'url': <'https://example.invalid/?q=%s'>}]",
                    Schema.cached_override['org.gnome.Epiphany'][
                        'search-engine-providers'])
                self.assertEqual('Yaru',
                                 Schema.cached_override[
                                     'org.gnome.desktop.sound']['theme-name'])
                log_error.assert_not_called()
            finally:
                Schema.cached_override = old_overrides

if __name__ == '__main__':
    unittest.main()
