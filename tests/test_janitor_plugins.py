import os
import shutil
import tempfile
import unittest

from ubuntutweak.janitor.mozilla_plugin import FirefoxCachePlugin

class TestJanitorPlugin(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='ubuntu-tweak-firefox-test-')
        self.old_app_path = FirefoxCachePlugin.app_path
        self.old_cache_path = FirefoxCachePlugin.cache_path
        FirefoxCachePlugin.app_path = os.path.join(self.root, 'mozilla', 'firefox')
        FirefoxCachePlugin.cache_path = os.path.join(self.root, 'cache', 'mozilla', 'firefox')
        os.makedirs(FirefoxCachePlugin.app_path)
        with open(os.path.join(FirefoxCachePlugin.app_path, 'profiles.ini'), 'w') as profiles:
            profiles.write('[General]\nStartWithLastProfile=1\n'
                           '[Profile0]\nName=default\nIsRelative=1\n'
                           'Path=5tzbwjwa.default\n')
        self.firefox_plugin = FirefoxCachePlugin()

    def test_firefox_plugin(self):
        expected = os.path.join(
            FirefoxCachePlugin.cache_path, '5tzbwjwa.default')
        self.assertEqual(expected, self.firefox_plugin.get_path())

    def tearDown(self):
        FirefoxCachePlugin.app_path = self.old_app_path
        FirefoxCachePlugin.cache_path = self.old_cache_path
        shutil.rmtree(self.root)

if __name__ == '__main__':
    unittest.main()
