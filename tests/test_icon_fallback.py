import os
import unittest

from gi.repository import Gtk

from ubuntutweak.common.consts import DATA_DIR
from ubuntutweak.utils import icon


class TestIconFallback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Gtk.init([])

    def assert_sized_pixbuf(self, pixbuf, size=24):
        self.assertIsNotNone(pixbuf)
        self.assertEqual(size, pixbuf.get_width())
        self.assertEqual(size, pixbuf.get_height())

    def test_legacy_and_missing_names_have_fallback_pixbufs(self):
        names = (
            'gtk-execute',
            'auth-sim-missing-symbolic',
            'network-cellular-signal-ok-secure-symbolic',
            'sysprof-disk',
            'ubuntu-tweak-test-missing-icon',
        )
        for name in names:
            self.assert_sized_pixbuf(icon.get_from_name(name, size=24))

    def test_icon_list_and_bad_file_fall_back(self):
        pixbuf = icon.get_from_list(
            ['ubuntu-tweak-test-missing-icon'], size=24)
        self.assert_sized_pixbuf(pixbuf)

        pixbuf = icon.get_from_file(
            os.path.join(DATA_DIR, 'pixmaps', 'missing-test-icon.png'),
            size=24)
        self.assert_sized_pixbuf(pixbuf)

    def test_bundled_application_icon_is_searchable(self):
        icon_info = icon.get_from_name(
            'ubuntu-tweak', size=24, only_path=True)
        self.assertIsNotNone(icon_info)
