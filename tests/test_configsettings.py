import os
import tempfile
import unittest
from unittest.mock import patch

from ubuntutweak.settings.configsettings import ConfigSetting
from ubuntutweak.settings.common import RawConfigSetting

class TestConfigSettings(unittest.TestCase):
    def setUp(self):
        self.unity_greeter_override_file = tempfile.NamedTemporaryFile(
            mode='w', delete=False)
        self.unity_greeter_override_file.write("[com.canonical.unity-greeter]\n"
        "draw-grid = true\n"
        "play-ready-sound = false\n"
        "background = '/usr/share/backgrounds/The_Forbidden_City_by_Daniel_Mathis.jpg'\n")
        self.unity_greeter_override_file.close()
        self.unity_greeter_override_path = self.unity_greeter_override_file.name

    def tearDown(self):
        os.unlink(self.unity_greeter_override_path)

    def test_config_settings(self):
        # draw grid
        draw_grid_setting_key = "%s::%s#%s" % (self.unity_greeter_override_path, 'com.canonical.unity-greeter', 'draw-grid')

        self.draw_grid_setting = ConfigSetting(draw_grid_setting_key, type=bool)
        self.assertEqual(True, self.draw_grid_setting.get_value())
        self.draw_grid_setting.set_value(False)
        self.assertEqual(False, self.draw_grid_setting.get_value())

        #try again the fuzz type
        self.draw_grid_setting = ConfigSetting(draw_grid_setting_key)
        self.assertEqual(False, self.draw_grid_setting.get_value())
        self.draw_grid_setting.set_value(True)
        self.assertEqual(True, self.draw_grid_setting.get_value())

        #play sound
        play_sound_key = self.get_key('play-ready-sound')
        self.play_sound_setting = ConfigSetting(play_sound_key)
        self.assertEqual(False, self.play_sound_setting.get_value())

        #background
        background_setting = ConfigSetting(self.get_key('background'), type=str)
        self.assertEqual('/usr/share/backgrounds/The_Forbidden_City_by_Daniel_Mathis.jpg', background_setting.get_value())
        #try again the fuzz type for str
        background_setting = ConfigSetting(self.get_key('background'))
        self.assertEqual("/usr/share/backgrounds/The_Forbidden_City_by_Daniel_Mathis.jpg", background_setting.get_value())

    def test_literal_percent_in_values(self):
        with open(self.unity_greeter_override_path, 'a') as config:
            config.write("search-url = 'https://example.invalid/?q=%s'\n")
        settings = RawConfigSetting(self.unity_greeter_override_path, type=str)
        self.assertEqual('https://example.invalid/?q=%s',
                         settings.get_value('com.canonical.unity-greeter',
                                            'search-url'))
        settings.set_value('com.canonical.unity-greeter', 'search-url',
                           'https://example.invalid/?q=%s&literal=100%')
        self.assertEqual('https://example.invalid/?q=%s&literal=100%',
                         settings.get_value('com.canonical.unity-greeter',
                                            'search-url'))

    def test_missing_override_section_uses_defaults_without_error(self):
        with tempfile.TemporaryDirectory() as directory:
            override = os.path.join(
                directory, '50_unity-greeter.gschema.override')
            with open(override, 'w'):
                pass
            key = "%s::%s#%s" % (
                override, 'com.canonical.unity-greeter', 'play-ready-sound')

            with patch.object(ConfigSetting, 'schema_path', directory), \
                    patch(
                        'ubuntutweak.settings.configsettings.Schema.load_schema',
                        return_value=True), \
                    patch(
                        'ubuntutweak.settings.configsettings.log.error') as error:
                setting = ConfigSetting(key, type=bool)
                self.assertIs(setting.get_value(), True)

                # A caller-supplied false value is a real default, not a cue
                # to use the schema default instead.
                setting = ConfigSetting(key, default=False, type=bool)
                self.assertIs(setting.get_value(), False)

            error.assert_not_called()

    def get_key(self, key):
        return "%s::%s#%s" % (self.unity_greeter_override_path, 'com.canonical.unity-greeter', key)


if __name__ == '__main__':
    unittest.main()
