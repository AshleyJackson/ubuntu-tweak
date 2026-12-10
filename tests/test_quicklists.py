import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from gi.repository import Gtk

from ubuntutweak.admins.quicklists import NewDesktopEntry, QuickLists
from ubuntutweak.modules import ModuleLoader
from ubuntutweak.settings.gsettings import (
    GSetting,
    GSettingKeyUnavailable,
    GSettingSchemaUnavailable,
)

class TestQuicklists(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='ubuntu-tweak-quicklists-test-')
        self.system_folder = os.path.join(self.root, 'system')
        self.user_folder = os.path.join(self.root, 'user')
        os.makedirs(self.system_folder)
        os.makedirs(self.user_folder)
        self.old_system_folder = NewDesktopEntry.system_folder
        self.old_user_folder = NewDesktopEntry.user_folder
        NewDesktopEntry.system_folder = self.system_folder
        NewDesktopEntry.user_folder = self.user_folder

        self._write_desktop_entry(
            'ubuntu-tweak.desktop',
            '[Desktop Entry]\nName=Ubuntu Tweak\n'
            'X-Ayatana-Desktop-Shortcuts=Overview;Apps;Tweaks;Admins;Janitor;\n'
            '[Overview Shortcut Group]\nName=Overview\nExec=ubuntu-tweak -f overview\n'
            'TargetEnvironment=Unity\n'
            '[Apps Shortcut Group]\nName=Apps\nExec=ubuntu-tweak -f apps\n'
            'TargetEnvironment=Unity\n'
            '[Tweaks Shortcut Group]\nName=Tweaks\nExec=ubuntu-tweak -f tweaks\n'
            'TargetEnvironment=Unity\n'
            '[Admins Shortcut Group]\nName=Admins\nExec=ubuntu-tweak -f admins\n'
            'TargetEnvironment=Unity\n'
            '[Janitor Shortcut Group]\nName=Janitor\nExec=ubuntu-tweak -f janitor\n'
            'TargetEnvironment=Unity\n')
        self._write_desktop_entry(
            'google-chrome.desktop',
            '[Desktop Entry]\nName=Google Chrome\n'
            'Actions=NewWindow;NewIncognito;\n'
            '[Desktop Action NewWindow]\nName=New Window\nExec=chrome --new-window\n'
            '[Desktop Action NewIncognito]\nName=New Incognito Window\n'
            'Exec=chrome --incognito\n')
        self._write_desktop_entry(
            'empathy.desktop', '[Desktop Entry]\nName=Empathy\n')

        self.entry = NewDesktopEntry(
            os.path.join(self.system_folder, 'ubuntu-tweak.desktop'))
        self.admin_gruop = 'Admins Shortcut Group'
        self.admin_name = 'Admins'
        self.admin_exec = 'ubuntu-tweak -f admins'
        self.admin_env = 'Unity'

        chrome_system = os.path.join(self.system_folder, 'google-chrome.desktop')
        chrome_user = os.path.join(self.user_folder, 'google-chrome.desktop')
        shutil.copy(chrome_system, chrome_user)
        self.chrome_entry = NewDesktopEntry(chrome_user)
        self.entry3 = NewDesktopEntry(
            os.path.join(self.system_folder, 'empathy.desktop'))

    def _write_desktop_entry(self, name, contents):
        path = os.path.join(self.system_folder, name)
        with open(path, 'w') as desktop_file:
            desktop_file.write(contents)
        return path

    def test_quicklists(self):
        print(self.entry3.groups())
        print(self.entry3.get('Actions'))
        print(self.entry3.get('X-Ayatana-Desktop-Shortcuts'))
        self.assertEqual(6, len(self.entry.groups()))
        self.assertEqual(5, len(self.entry.get_actions()))
        self.assertEqual(self.admin_name, self.entry.get('Name', self.admin_gruop))
        self.assertEqual(self.admin_exec, self.entry.get('Exec', self.admin_gruop))
        self.assertEqual('Unity', self.entry.get('TargetEnvironment', self.admin_gruop))
        self.assertEqual(False, self.entry.is_user_desktop_file())
        self.assertEqual(False, self.entry.can_reset())

        self.assertEqual(True, self.chrome_entry.is_user_desktop_file())
        self.assertEqual(True, self.chrome_entry.can_reset())

        #test reorder
        current_order = self.chrome_entry.get_actions()
        new_order = list(reversed(current_order))
        self.chrome_entry.reorder_actions(new_order)
        self.assertEqual(new_order, self.chrome_entry.get_actions())

        #remove action
        self.chrome_entry.remove_action('NewIncognito')
        self.assertEqual(['NewWindow'], self.chrome_entry.get_actions())
        self.chrome_entry.remove_action('NewWindow')
        self.assertEqual([], self.chrome_entry.get_actions())

        # test reset
        self.chrome_entry.reset()
        self.assertEqual(['NewWindow', 'NewIncognito'], self.chrome_entry.get_actions())

    def tearDown(self):
        NewDesktopEntry.system_folder = self.old_system_folder
        NewDesktopEntry.user_folder = self.old_user_folder
        shutil.rmtree(self.root)


class TestQuicklistsAvailability(unittest.TestCase):
    def test_module_is_not_loaded_without_unity_launcher_schema(self):
        with patch.object(GSetting, 'is_available', return_value=False), \
             patch.object(ModuleLoader, 'is_supported_desktop', return_value=True), \
             patch.object(ModuleLoader, 'is_supported_distro', return_value=True):
            self.assertFalse(ModuleLoader.is_module_active('QuickLists', QuickLists))

    def test_module_remains_available_with_unity_launcher_schema(self):
        with patch.object(GSetting, 'is_available', return_value=True), \
             patch.object(ModuleLoader, 'is_supported_desktop', return_value=True), \
             patch.object(ModuleLoader, 'is_supported_distro', return_value=True):
            self.assertTrue(ModuleLoader.is_module_active('QuickLists', QuickLists))

    def test_constructor_shows_unavailable_message_when_schema_is_missing(self):
        for error in (GSettingSchemaUnavailable('Schema is not installed'),
                      GSettingKeyUnavailable('favorites key is not installed')):
            with self.subTest(error=type(error).__name__), \
                 patch('ubuntutweak.admins.quicklists.GSetting',
                       side_effect=error):
                module = QuickLists()
                try:
                    children = module.inner_vbox.get_children()
                    self.assertEqual(1, len(children))
                    self.assertIsInstance(children[0], Gtk.Label)
                    self.assertIn('Unity Launcher settings',
                                  children[0].get_text())
                finally:
                    module.destroy()


if __name__ == '__main__':
    unittest.main()
