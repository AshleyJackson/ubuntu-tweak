import os
import shutil
import tarfile
import tempfile
import unittest
from io import BytesIO

from ubuntutweak.utils.tar import ThemeFile

class TestThemeFile(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='ubuntu-tweak-theme-test-')
        self.dark_root = 'ut-theme-dark-%s' % os.getpid()
        self.light_root = 'ut-theme-light-%s' % os.getpid()
        self.icon_path1 = os.path.join(self.root, 'dark.tar.gz')
        self.icon_path2 = os.path.join(self.root, 'light.tar.gz')
        self._write_theme_archive(
            self.icon_path1,
            '%s/ubuntu-mono-dark/index.theme' % self.dark_root,
            'Ubuntu-Mono-Dark')
        self._write_theme_archive(
            self.icon_path2,
            './%s/index.theme' % self.light_root,
            'Ubuntu-Mono-Light')

    def _write_theme_archive(self, archive_path, member_name, theme_name):
        contents = '[Icon Theme]\nName=%s\n' % theme_name
        archive = tarfile.open(archive_path, 'w:gz')
        try:
            member = tarfile.TarInfo(member_name)
            member.size = len(contents)
            archive.addfile(member, BytesIO(contents.encode('utf-8')))
        finally:
            archive.close()

    def test_theme_file(self):
        tf1 = ThemeFile(self.icon_path1)
        self.assertEqual(tf1.is_theme(), True)
        self.assertEqual(tf1.theme_name, 'Ubuntu-Mono-Dark')
        self.assertEqual(tf1.install_name, 'ubuntu-mono-dark')

        tf2 = ThemeFile(self.icon_path2)
        self.assertEqual(tf2.is_theme(), True)
        self.assertEqual(tf2.theme_name, 'Ubuntu-Mono-Light')
        self.assertEqual(tf2.install_name, 'light')
        self.theme_files = [tf1, tf2]

    def tearDown(self):
        for theme_file in getattr(self, 'theme_files', []):
            theme_file._tarfile.close()
        shutil.rmtree(self.root)
        shutil.rmtree(os.path.join('/tmp', self.dark_root), ignore_errors=True)
        shutil.rmtree(os.path.join('/tmp', self.light_root), ignore_errors=True)

if __name__ == '__main__':
    unittest.main()
