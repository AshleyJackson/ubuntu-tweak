import configparser
import gettext
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


class TestInstalledResources(unittest.TestCase):
    def test_bundle_uses_host_wayland_libraries(self):
        build_script = Path(__file__).resolve().parent.parent / \
            'build' / 'docker' / 'build-bundle.sh'
        script = build_script.read_text(encoding='utf-8')

        self.assertIn('libwayland-*.so*) return 0 ;;', script)
        self.assertIn(
            'host Wayland libraries must not be bundled', script)

    def _copy_source(self, target):
        source = Path(__file__).resolve().parent.parent
        shutil.copytree(
            source, target,
            ignore=shutil.ignore_patterns(
                '.git', 'build', 'dist', '__pycache__', '*.pyc', '*.egg-info'))

    def test_normal_install_includes_translated_resources(self):
        with tempfile.TemporaryDirectory(prefix='ubuntu-tweak-install-test-') as tmp:
            project = Path(tmp) / 'source'
            root = Path(tmp) / 'root'
            self._copy_source(project)
            result = subprocess.run(
                [os.environ.get('UT_PACKAGING_PYTHON', sys.executable),
                 'setup.py', 'install', '--root', str(root),
                 '--prefix', '/usr'],
                cwd=project, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True)
            self.assertEqual(0, result.returncode, result.stdout)

            share = root / 'usr' / 'share'
            policy = share / 'polkit-1/actions/com.ubuntu-tweak.daemon.policy'
            desktop = share / 'applications/ubuntu-tweak.desktop'
            self.assertTrue(policy.is_file(), 'PolicyKit policy is not installed')
            self.assertTrue(desktop.is_file(), 'Desktop entry is not installed')

            apps_page = share / 'ubuntu-tweak' / 'utapp'
            for filename in ('index.html', 'app.css', 'app.js',
                             'applications.json',
                             'applicationcategories.json'):
                self.assertTrue(
                    (apps_page / filename).is_file(),
                    'Local Apps page resource is not installed: %s' % filename)
            catalog = json.loads(
                (apps_page / 'applications.json').read_text(encoding='utf-8'))
            apps = catalog['objects']
            self.assertGreaterEqual(len(apps), 100)
            for app in apps:
                self.assertTrue(
                    (apps_page / app['logo']).is_file(),
                    'Bundled app icon is missing: %s' % app['logo'])
            for filename in ('THUNDERBIRD-LICENSE.txt', 'MPL-2.0.txt'):
                self.assertTrue(
                    (apps_page / 'icons' / filename).is_file(),
                    'Bundled icon license is missing: %s' % filename)

            tree = ET.parse(policy)
            actions = tree.findall('action')
            self.assertEqual(
                {'com.ubuntu-tweak.daemon.tweak',
                 'com.ubuntu-tweak.daemon.clean',
                 'com.ubuntu-tweak.daemon.edit-sources',
                 'com.ubuntu-tweak.daemon.packages'},
                {action.get('id') for action in actions})
            self.assertTrue(all(action.find('description') is not None
                                and action.find('message') is not None
                                for action in actions))
            self.assertFalse(tree.findall('.//_description'))
            self.assertFalse(tree.findall('.//_message'))
            self.assertTrue(tree.findall(
                ".//description[@{http://www.w3.org/XML/1998/namespace}lang='fr']"))

            entry = configparser.ConfigParser(interpolation=None)
            entry.read(desktop, encoding='utf-8')
            self.assertEqual('ubuntu-tweak', entry['Desktop Entry']['Exec'])
            self.assertIn('Overview Shortcut Group', entry.sections())
            self.assertIn('comment[fr]', entry['Desktop Entry'])

            locales = share / 'locale'
            expected_languages = {po.stem for po in (project / 'po').glob('*.po')}
            installed_languages = {
                path.parent.parent.name for path in locales.glob(
                    '*/LC_MESSAGES/ubuntu-tweak.mo')}
            self.assertEqual(expected_languages, installed_languages)
            translations = gettext.translation(
                'ubuntu-tweak', localedir=str(locales), languages=['fr'])
            self.assertEqual('Aperçu', translations.gettext('Overview'))
            self.assertTrue(
                (share / 'icons/hicolor/48x48/apps/ubuntu-tweak.png').is_file())

    def test_build_i18n_respects_explicit_build_directory(self):
        with tempfile.TemporaryDirectory(prefix='ubuntu-tweak-i18n-test-') as tmp:
            project = Path(tmp) / 'source'
            output = Path(tmp) / 'generated'
            self._copy_source(project)
            result = subprocess.run(
                [os.environ.get('UT_PACKAGING_PYTHON', sys.executable),
                 'setup.py', 'build_i18n', '--build-dir', str(output)],
                cwd=project, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True)
            self.assertEqual(0, result.returncode, result.stdout)
            self.assertTrue((output / 'ubuntu-tweak.desktop').is_file())
            self.assertTrue((output / 'com.ubuntu-tweak.daemon.policy').is_file())
            self.assertTrue((output / 'locale/fr/LC_MESSAGES/ubuntu-tweak.mo').is_file())

    def test_build_i18n_reports_missing_tools(self):
        with tempfile.TemporaryDirectory(prefix='ubuntu-tweak-i18n-test-') as tmp:
            project = Path(tmp) / 'source'
            output = Path(tmp) / 'generated'
            self._copy_source(project)
            env = dict(os.environ, PATH='')
            result = subprocess.run(
                [os.environ.get('UT_PACKAGING_PYTHON', sys.executable),
                 'setup.py', 'build_i18n', '--build-dir', str(output)],
                cwd=project, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, env=env)
            self.assertNotEqual(0, result.returncode)
            self.assertIn('intltool-merge', result.stdout)
            self.assertFalse((output / 'ubuntu-tweak.desktop').exists())
