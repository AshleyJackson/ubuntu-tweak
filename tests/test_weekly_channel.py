import json
import unittest
from unittest.mock import patch

from ubuntutweak.common.metadata import (
    get_channel,
    is_nightly,
    is_weekly,
    is_weekly_channel,
    normalize_channel,
    normalize_update_channel,
)
from ubuntutweak.diagnostics import sentry
from ubuntutweak.updater.github import GitHubUpdater, UpdateError


class TestWeeklyChannelCompatibility(unittest.TestCase):
    def test_legacy_nightly_channel_normalizes_to_weekly(self):
        self.assertEqual('weekly', normalize_channel('nightly'))
        self.assertEqual('weekly', normalize_update_channel('nightly'))
        self.assertEqual('stable', normalize_update_channel('unknown'))
        self.assertTrue(is_weekly_channel('weekly'))
        self.assertTrue(is_weekly_channel('nightly'))
        self.assertFalse(is_weekly_channel('stable'))

    def test_build_metadata_and_legacy_helper_use_weekly_channel(self):
        with patch(
                'ubuntutweak.common.metadata.get_build_metadata',
                return_value={'channel': 'nightly'}):
            self.assertEqual('weekly', get_channel())
            self.assertTrue(is_weekly())
            self.assertTrue(is_nightly())

    @patch('ubuntutweak.updater.github.get_build_metadata',
           return_value={'channel': 'stable', 'version': '0.8.8'})
    @patch('ubuntutweak.updater.github._http_get')
    def test_weekly_and_legacy_channels_select_a_prerelease(
            self, http_get, _metadata):
        releases = [
            {'tag_name': 'draft-weekly', 'draft': True, 'prerelease': True},
            {'tag_name': 'stable-release', 'draft': False,
             'prerelease': False},
            {'tag_name': 'weekly-first', 'draft': False, 'prerelease': True},
            {'tag_name': 'weekly-second', 'draft': False, 'prerelease': True},
        ]
        http_get.return_value = (json.dumps(releases).encode('utf-8'), None)

        for channel in ('weekly', 'nightly'):
            with self.subTest(channel=channel):
                updater = GitHubUpdater(
                    repo='owner/repository', channel=channel)
                release = updater.get_release()

                self.assertEqual('weekly', updater.channel)
                self.assertEqual('weekly-first', release['tag_name'])
                http_get.assert_called_with(
                    'https://api.github.com/repos/owner/repository/releases'
                    '?per_page=20')

    @patch('ubuntutweak.updater.github.get_build_metadata',
           return_value={'channel': 'stable', 'version': '0.8.8'})
    @patch('ubuntutweak.updater.github._http_get')
    def test_weekly_channel_reports_missing_prerelease(
            self, http_get, _metadata):
        http_get.return_value = (
            json.dumps([{'draft': False, 'prerelease': False}]).encode('utf-8'),
            None)

        with self.assertRaisesRegex(UpdateError, 'No weekly prerelease'):
            GitHubUpdater(channel='weekly').get_release()

    def test_sentry_default_is_enabled_for_weekly_and_legacy_channels(self):
        old_client = sentry._CLIENT
        old_hook = sentry._OLD_EXCEPTHOOK
        old_sys_hook = sentry.sys.excepthook
        try:
            for channel in ('weekly', 'nightly'):
                with self.subTest(channel=channel), \
                        patch.object(sentry, '_CLIENT', None), \
                        patch.object(sentry, '_OLD_EXCEPTHOOK', None), \
                        patch.object(sentry.sys, 'excepthook'), \
                        patch.object(sentry, 'SentryReporter') as reporter:
                    reporter.return_value.enabled = True
                    client = sentry.init_error_reporting(
                        dsn='test-dsn', channel=channel)
                    self.assertIs(client, reporter.return_value)
                    reporter.assert_called_once_with(
                        'test-dsn', channel=channel)
        finally:
            sentry._CLIENT = old_client
            sentry._OLD_EXCEPTHOOK = old_hook
            sentry.sys.excepthook = old_sys_hook


if __name__ == '__main__':
    unittest.main()
