import unittest
from unittest.mock import Mock, patch

from ubuntutweak.backends.daemon import Daemon, build_apt_command
from ubuntutweak.policykit import PK_ACTION_PACKAGES


class TestDaemonPackageCommands(unittest.TestCase):
    def make_daemon(self):
        daemon = object.__new__(Daemon)
        daemon.p = None
        daemon._check_permission = Mock()
        daemon._setup_non_block_io = Mock()
        return daemon

    def test_builds_safe_install_and_remove_commands(self):
        self.assertEqual(
            ['/usr/bin/apt-get', '-y', 'install', '--', 'vlc'],
            build_apt_command('install', ['vlc']))
        self.assertEqual(
            ['/usr/bin/apt-get', '-y', 'remove', '--', 'vlc'],
            build_apt_command('remove', ['vlc']))
        self.assertEqual(
            ['/usr/bin/apt-get', '-y', 'install', '--', 'libfoo:amd64'],
            build_apt_command('install', ['libfoo:amd64']))

    def test_rejects_empty_or_non_package_arguments(self):
        for packages in ([], ['--force-yes'], ['foo;apt-get'], ['../foo']):
            with self.subTest(packages=packages):
                with self.assertRaises(ValueError):
                    build_apt_command('install', packages)
        with self.assertRaises(ValueError):
            build_apt_command('upgrade', ['vlc'])

    def test_daemon_checks_policy_and_launches_noninteractive_install(self):
        daemon = self.make_daemon()
        process = Mock()
        process.stdout = Mock()

        with patch('ubuntutweak.backends.daemon.subprocess.Popen',
                   return_value=process) as popen:
            daemon._run_package_command('install', ['vlc'], ':1.42')

        daemon._check_permission.assert_called_once_with(
            ':1.42', PK_ACTION_PACKAGES)
        daemon._setup_non_block_io.assert_called_once_with(process.stdout)
        self.assertEqual(
            ['/usr/bin/apt-get', '-y', 'install', '--', 'vlc'],
            popen.call_args.args[0])
        self.assertNotIn('sudo', popen.call_args.args[0])
        self.assertNotIn('--force-yes', popen.call_args.args[0])
        self.assertEqual(
            'noninteractive',
            popen.call_args.kwargs['env']['DEBIAN_FRONTEND'])

    def test_dbus_methods_dispatch_install_and_remove(self):
        daemon = self.make_daemon()
        with patch.object(daemon, '_run_package_command') as run:
            daemon.install_select_pkgs(['vlc'], sender=':1.42')
            daemon.remove_select_pkgs(['vlc'], sender=':1.42')

        self.assertEqual(
            [('install', ['vlc'], ':1.42'),
             ('remove', ['vlc'], ':1.42')],
            [call.args for call in run.call_args_list])

    def test_get_cmd_pipe_decodes_streaming_bytes(self):
        daemon = self.make_daemon()
        daemon.p = Mock()
        daemon.p.poll.return_value = None
        daemon.p.stdout.readline.return_value = b'Reading packages...\n'

        self.assertEqual(
            ('Reading packages...\n', 'None'),
            tuple(daemon.get_cmd_pipe()))

    def test_get_cmd_pipe_decodes_finished_output_bytes(self):
        daemon = self.make_daemon()
        daemon.p = Mock()
        daemon.p.poll.return_value = 1
        daemon.p.stdout.readlines.return_value = [
            b'Reading package lists...\n',
            b'Package transaction failed\n',
        ]

        self.assertEqual(
            ('Reading package lists...\nPackage transaction failed\n', '1'),
            tuple(daemon.get_cmd_pipe()))
        self.assertIsNone(daemon.p)
