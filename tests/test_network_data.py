import io
import os
import tempfile
import unittest
from unittest.mock import patch

from ubuntutweak.network import utdata


class _SettingRecorder(object):
    def __init__(self):
        self.values = []

    def set_value(self, value):
        self.values.append(value)


class TestUpdateFunction(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix='ubuntu-tweak-update-test-')
        with open(os.path.join(self.folder, 'timestamp'), 'w') as timestamp:
            timestamp.write('1')

    def tearDown(self):
        import shutil
        shutil.rmtree(self.folder)

    @patch('ubuntutweak.network.utdata.urllib.request.urlopen')
    def test_update_version_bytes_are_decoded(self, urlopen):
        urlopen.return_value = io.BytesIO(b'2')
        update_setting = _SettingRecorder()
        version_setting = _SettingRecorder()

        updated = utdata.check_update_function(
            'https://example.invalid/version',
            self.folder,
            update_setting,
            version_setting,
            True)

        self.assertTrue(updated)
        self.assertEqual([True], update_setting.values)
        self.assertEqual(['2'], version_setting.values)
