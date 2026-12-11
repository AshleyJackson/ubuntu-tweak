import os
import unittest

from tests.gui_support import create_window, destroy_window


@unittest.skipIf(
    os.environ.get('UT_DOCKER_TESTS') == '1',
    'the fresh-bundle Xvfb smoke test asserts actual 1000x750 geometry')
class TestMainWindowSize(unittest.TestCase):
    def setUp(self):
        self.window = create_window()

    def tearDown(self):
        destroy_window(self.window)

    def test_main_window_is_fixed_at_1000_by_750(self):
        self.assertFalse(self.window.mainwindow.get_resizable())
        self.assertEqual((1000, 750), self.window.mainwindow.get_default_size())
