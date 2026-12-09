import unittest

from ubuntutweak.settings.gsettings import GSetting
from tests.gui_support import create_window, destroy_window

class TestRecently(unittest.TestCase):
    def setUp(self):
        self.window = create_window()
        self.window.loaded_modules = {}
        self.window.modules_index = {}
        self.window.navigation_dict = {'tweaks': [None, None]}
        self.setting = GSetting('com.ubuntu-tweak.tweak.recently-used')

    def test_recently(self):
        self.setting.set_value([])
        self.assertEqual(self.setting.get_value(), [])

        self.window._load_module('Icons')
        self.assertEqual(self.setting.get_value(), ['Icons'])

        self.window._load_module('Nautilus')
        self.assertEqual(self.setting.get_value(), ['Nautilus', 'Icons'])

    def tearDown(self):
        self.setting.set_value([])
        destroy_window(self.window)

if __name__ == '__main__':
    unittest.main()
