import unittest

from tests.gui_support import create_window, destroy_window


class TestMainWindowSize(unittest.TestCase):
    def setUp(self):
        self.window = create_window()

    def tearDown(self):
        destroy_window(self.window)

    def test_main_window_is_fixed_at_800_by_600(self):
        self.assertFalse(self.window.mainwindow.get_resizable())
        self.assertEqual((800, 600), self.window.mainwindow.get_default_size())
