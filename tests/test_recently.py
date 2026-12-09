import unittest

from ubuntutweak.settings.gsettings import GSetting
from ubuntutweak.main import UbuntuTweakWindow

class TestRecently(unittest.TestCase):
    def setUp(self):
        self.window = UbuntuTweakWindow.__new__(UbuntuTweakWindow)
        self.setting = GSetting('com.ubuntu-tweak.tweak.recently-used')
        self.window.recently_used_settings = self.setting

    def test_recently(self):
        self.setting.set_value([])
        self.assertEqual(self.setting.get_value(), [])

        self.window.log_used_module('Icons')
        self.assertEqual(self.setting.get_value(), ['Icons'])

        self.window.log_used_module('Nautilus')
        self.assertEqual(self.setting.get_value(), ['Nautilus', 'Icons'])

    def tearDown(self):
        self.setting.set_value([])

if __name__ == '__main__':
    unittest.main()
