import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from gi.repository import Gtk

from ubuntutweak.admins import desktoprecovery


def _directory_process(output):
    def run(command, **kwargs):
        return subprocess.Popen(
            [sys.executable, '-c',
             'import sys; sys.stdout.buffer.write(%r)' % output],
            **kwargs)
    return run


class TestSettingView(unittest.TestCase):
    def test_update_model_reads_sorted_text_directories(self):
        Gtk.init([])
        view = desktoprecovery.SettingView()
        output = '/apps/été\n/apps/zeta\n/apps/alpha\n'.encode('utf-8')
        with patch.object(desktoprecovery, 'Popen',
                          side_effect=_directory_process(output)), \
             patch.object(desktoprecovery.icon, 'get_from_name', return_value=None):
            view.update_model('/apps')

        self.assertEqual(
            [('/apps/alpha', 'alpha'), ('/apps/zeta', 'zeta'),
             ('/apps/été', 'été')],
            [(row[view.COLUMN_DIR], row[view.COLUMN_TITLE])
             for row in view.model])

    def test_update_model_clears_previous_rows_for_empty_output(self):
        Gtk.init([])
        view = desktoprecovery.SettingView()
        view.model.append((None, '/apps/old', 'old'))
        with patch.object(desktoprecovery, 'Popen',
                          side_effect=_directory_process(b'')):
            view.update_model('/apps')
        self.assertEqual(0, len(view.model))

    def test_update_model_clears_previous_rows_when_command_fails_to_start(self):
        Gtk.init([])
        view = desktoprecovery.SettingView()
        view.model.append((None, '/apps/old', 'old'))
        with patch.object(desktoprecovery, 'Popen',
                          side_effect=OSError('gconftool-2 unavailable')):
            with self.assertRaisesRegex(OSError, 'unavailable'):
                view.update_model('/apps')
        self.assertEqual(0, len(view.model))


class TestDesktopRecoveryCategorySelection(unittest.TestCase):
    def test_selecting_categories_loads_saved_setting_directories(self):
        Gtk.init([])
        outputs = {
            '/apps': b'/apps/zeta\n/apps/alpha\n',
            '/desktop': '/desktop/été\n'.encode('utf-8'),
            '/system': b'',
        }

        def run(command, **kwargs):
            return _directory_process(outputs[command[-1]])(command, **kwargs)

        with tempfile.TemporaryDirectory() as config_root, \
             patch.object(desktoprecovery, 'CONFIG_ROOT', config_root), \
             patch.object(desktoprecovery, 'Popen', side_effect=run), \
             patch.object(desktoprecovery.icon, 'get_from_name', return_value=None):
            window = Gtk.Window()
            recovery = desktoprecovery.DesktopRecovery()
            window.add(recovery)
            window.show_all()
            try:
                self.assertEqual(
                    ['/apps/alpha', '/apps/zeta'],
                    [row[recovery.settingview.COLUMN_DIR]
                     for row in recovery.settingview.model])
                recovery.cate_selection.select_path(Gtk.TreePath.new_from_indices([1]))
                self.assertEqual('/desktop', recovery.dir_label.get_text())
                self.assertEqual(
                    [('/desktop/été', 'été')],
                    [(row[recovery.settingview.COLUMN_DIR],
                      row[recovery.settingview.COLUMN_TITLE])
                     for row in recovery.settingview.model])
                recovery.cate_selection.select_path(Gtk.TreePath.new_from_indices([2]))
                self.assertEqual('/system', recovery.dir_label.get_text())
                self.assertEqual(0, len(recovery.settingview.model))
            finally:
                window.destroy()


class TestBackupProgressDialog(unittest.TestCase):
    def test_backup_uses_text_directory_names(self):
        with tempfile.TemporaryDirectory() as directory:
            summary = Path(directory) / 'summary.xml'
            dialog = SimpleNamespace(
                directory='/apps', file_name='backup',
                set_progress_text=Mock(), set_fraction=Mock(), destroy=Mock(),
                error=False)
            original = dict(zip(
                desktoprecovery.BackupProgressDialog.process_data.__code__.co_freevars,
                desktoprecovery.BackupProgressDialog.process_data.__closure__
            ))['func'].cell_contents
            with patch.object(desktoprecovery, 'Popen',
                              side_effect=_directory_process(
                                  '/apps/été\n/apps/alpha\n'.encode('utf-8'))), \
                 patch.object(desktoprecovery, 'do_backup_task',
                              return_value=(None, None)) as backup, \
                 patch.object(desktoprecovery, 'build_backup_path',
                              side_effect=lambda path, name: (
                                  str(summary) if path == '/apps'
                                  else directory + path + '.xml')), \
                 patch.object(Gtk, 'events_pending', return_value=False):
                original(dialog)

            self.assertEqual(
                ['/apps/alpha', '/apps/été'],
                [call.args[0] for call in backup.call_args_list])
            self.assertEqual(
                directory + '/apps/alpha.xml\n' + directory + '/apps/été.xml',
                summary.read_text())
            dialog.destroy.assert_called_once()

    def test_backup_error_does_not_write_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            summary = Path(directory) / 'summary.xml'
            dialog = SimpleNamespace(
                directory='/apps', file_name='backup',
                set_progress_text=Mock(), set_fraction=Mock(), destroy=Mock(),
                error=False)
            original = dict(zip(
                desktoprecovery.BackupProgressDialog.process_data.__code__.co_freevars,
                desktoprecovery.BackupProgressDialog.process_data.__closure__
            ))['func'].cell_contents
            with patch.object(desktoprecovery, 'Popen',
                              side_effect=_directory_process(b'/apps/alpha\n')), \
                 patch.object(desktoprecovery, 'do_backup_task',
                              return_value=(None, 'backup failed')), \
                 patch.object(desktoprecovery, 'build_backup_path',
                              return_value=str(summary)), \
                 patch.object(Gtk, 'events_pending', return_value=False):
                original(dialog)

            self.assertTrue(dialog.error)
            self.assertFalse(summary.exists())
            dialog.destroy.assert_called_once()
