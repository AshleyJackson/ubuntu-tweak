import os
import tempfile
import unittest
from unittest.mock import patch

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

    def test_guess_from_path_reads_binary_files_without_text_decoding(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            filepath = os.path.join(temp_dir, 'binary-icon.bin')
            with open(filepath, 'wb') as stream:
                stream.write(b'A' * 133 + b'\xb5' + b'\x8b')

            fallback = object()
            with patch.object(icon, 'get_from_mime_type',
                              return_value=fallback) as get_from_mime_type:
                self.assertIs(icon.guess_from_path(filepath), fallback)

        get_from_mime_type.assert_called_once()

    def test_bundled_application_icon_is_searchable(self):
        icon_info = icon.get_from_name(
            'ubuntu-tweak', size=24, only_path=True)
        self.assertIsNotNone(icon_info)
