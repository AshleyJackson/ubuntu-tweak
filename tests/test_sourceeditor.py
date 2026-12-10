import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ubuntutweak.admins.sourceeditor import (
    SourceEditor,
    get_backup_name,
    get_source_files,
)


class FakeListModel:
    def __init__(self):
        self.rows = []

    def clear(self):
        self.rows.clear()

    def append(self, row):
        self.rows.append(row)

    def __getitem__(self, index):
        return self.rows[0]


class FakeSelection:
    def get_selected(self):
        return None, object()


class FakeComboBox:
    def set_active(self, index):
        self.active_index = index


class TestSourceFileDiscovery(unittest.TestCase):
    def test_discovers_deb822_files_and_prefers_ubuntu_sources(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            sources_dir = os.path.join(temp_dir, 'sources.list.d')
            os.mkdir(sources_dir)
            source_list = os.path.join(temp_dir, 'sources.list')
            paths = (
                os.path.join(sources_dir, 'ubuntu.sources'),
                os.path.join(sources_dir, 'vendor.sources'),
                os.path.join(sources_dir, 'third-party.list'),
            )
            for path in (source_list,) + paths:
                with open(path, 'w') as source_file:
                    source_file.write('')
            os.mkdir(os.path.join(sources_dir, 'ignored.sources'))
            with open(os.path.join(sources_dir, 'ignored.conf'), 'w') as source_file:
                source_file.write('')

            self.assertEqual(
                [(paths[0], 'ubuntu.sources'),
                 (source_list, 'sources.list'),
                 (paths[2], 'third-party.list'),
                 (paths[1], 'vendor.sources')],
                get_source_files(source_list, sources_dir))

    def test_keeps_legacy_sources_list_when_sources_directory_is_missing(self):
        source_list = '/tmp/legacy-sources.list'

        self.assertEqual(
            [(source_list, 'legacy-sources.list')],
            get_source_files(source_list, '/tmp/missing-sources-list.d'))

    def test_update_source_model_lists_and_prioritizes_ubuntu_sources(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            sources_dir = os.path.join(temp_dir, 'sources.list.d')
            os.mkdir(sources_dir)
            source_list = os.path.join(temp_dir, 'sources.list')
            ubuntu_sources = os.path.join(sources_dir, 'ubuntu.sources')
            for path in (source_list, ubuntu_sources):
                with open(path, 'w') as source_file:
                    source_file.write('')

            model = FakeListModel()
            editor = SimpleNamespace(list_model=model)
            files = get_source_files(source_list, sources_dir)
            with patch('ubuntutweak.admins.sourceeditor.get_source_files',
                       return_value=files):
                SourceEditor.update_source_model(editor)

            self.assertEqual(
                [(ubuntu_sources, 'ubuntu.sources'),
                 (source_list, 'sources.list')],
                model.rows)


class TestSourceBackupNames(unittest.TestCase):
    def test_extracts_backup_name_for_deb822_source_file(self):
        self.assertEqual(
            '2026-12-10-17-37',
            get_backup_name(
                '/etc/apt/sources.list.d/ubuntu.sources',
                '/etc/apt/sources.list.d/ubuntu.sources.2026-12-10-17-37.save'))

    def test_extracts_backup_name_for_legacy_source_list_file(self):
        self.assertEqual(
            'manual-backup',
            get_backup_name(
                '/etc/apt/sources.list',
                '/etc/apt/sources.list.manual-backup.save'))

    def test_update_backup_model_labels_deb822_backups(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = os.path.join(temp_dir, 'ubuntu.sources')
            backup_path = source_path + '.manual-backup.save'
            with open(source_path, 'w') as source_file:
                source_file.write('')
            with open(backup_path, 'w') as backup_file:
                backup_file.write('')

            source_model = FakeListModel()
            source_model.append((source_path, 'ubuntu.sources'))
            backup_model = FakeListModel()
            editor = SimpleNamespace(
                list_selection=FakeSelection(),
                backup_model=backup_model,
                backup_combobox=FakeComboBox(),
                _authenticated=False,
                infobar=SimpleNamespace(hide=lambda: None),
                backup_edit_button=SimpleNamespace(set_sensitive=lambda value: None),
                backup_delete_button=SimpleNamespace(set_sensitive=lambda value: None),
                recover_button=SimpleNamespace(set_sensitive=lambda value: None),
                backup_view_button=SimpleNamespace(set_sensitive=lambda value: None),
            )

            with patch.object(FakeSelection, 'get_selected',
                              return_value=(source_model, object())):
                SourceEditor.update_backup_model(editor)

            self.assertEqual([(backup_path, 'manual-backup')], backup_model.rows)
            self.assertEqual(0, editor.backup_combobox.active_index)
