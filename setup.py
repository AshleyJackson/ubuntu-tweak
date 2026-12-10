import glob
import os

from distutils.command.build import build
from distutils.command.install_data import install_data
from setuptools import Command, setup, find_packages
from ubuntutweak import __version__


class build_i18n(Command):
    description = 'build translated desktop, PolicyKit, and gettext resources'
    user_options = [('build-dir=', None, 'directory for generated resources')]

    def initialize_options(self):
        self.build_dir = None

    def finalize_options(self):
        if self.build_dir is None:
            self.set_undefined_options('build', ('build_base', 'build_dir'))
            self.build_dir = os.path.join(self.build_dir, 'i18n')

    def run(self):
        self.mkpath(self.build_dir)
        cache = '--cache=' + os.path.join(self.build_dir, 'intltool-cache')
        for style, source, target in (
                ('--desktop-style', 'data/ubuntu-tweak.desktop.in',
                 'ubuntu-tweak.desktop'),
                ('--xml-style', 'data/com.ubuntu-tweak.daemon.policy.in',
                 'com.ubuntu-tweak.daemon.policy')):
            self.spawn(['intltool-merge', '--quiet', style, cache, 'po',
                        source, os.path.join(self.build_dir, target)])

        for po in sorted(glob.glob('po/*.po')):
            language = os.path.splitext(os.path.basename(po))[0]
            target_dir = os.path.join(
                self.build_dir, 'locale', language, 'LC_MESSAGES')
            self.mkpath(target_dir)
            self.spawn(['msgfmt', po, '-o',
                        os.path.join(target_dir, 'ubuntu-tweak.mo')])

    def get_data_files(self):
        files = [
            ('share/applications',
             [os.path.join(self.build_dir, 'ubuntu-tweak.desktop')]),
            ('share/polkit-1/actions',
             [os.path.join(self.build_dir, 'com.ubuntu-tweak.daemon.policy')]),
        ]
        for po in sorted(glob.glob('po/*.po')):
            language = os.path.splitext(os.path.basename(po))[0]
            locale_dir = os.path.join('locale', language, 'LC_MESSAGES')
            files.append((os.path.join('share', locale_dir),
                          [os.path.join(self.build_dir, locale_dir,
                                        'ubuntu-tweak.mo')]))
        return files


class build_with_i18n(build):
    sub_commands = build.sub_commands + [('build_i18n', None)]


class install_data_with_i18n(install_data):
    def run(self):
        self.run_command('build_i18n')
        i18n = self.get_finalized_command('build_i18n')
        self.data_files = list(self.data_files or []) + i18n.get_data_files()
        super().run()


icon_files = [
    ('share/icons/hicolor/%s/apps' % os.path.basename(
        os.path.dirname(os.path.dirname(icon))), [icon])
    for icon in sorted(glob.glob('data/icons/*/apps/*.png'))
]

setup(name='ubuntu-tweak',
      version=__version__,
      python_requires='>=3.9',
      description='magic tool to configure Ubuntu',
      author='TualatriX',  
      author_email='tualatrix@gmail.com',
      url='http://ubuntu-tweak.com',
      scripts=['ubuntu-tweak'],
      packages=find_packages(exclude=['tests']),
      cmdclass={'build': build_with_i18n, 'build_i18n': build_i18n,
                'install_data': install_data_with_i18n},
      data_files=[
          ('../etc/dbus-1/system.d/', ['data/ubuntu-tweak-daemon.conf']),
          ('share/dbus-1/system-services', ['data/com.ubuntu_tweak.daemon.service']),
          ('share/glib-2.0/schemas', ['data/com.ubuntu-tweak.tweak.gschema.xml']),
          ('share/ubuntu-tweak/ui/', glob.glob('data/ui/*.ui')),
          ('share/ubuntu-tweak/pixmaps/', glob.glob('data/pixmaps/*.png')),
          ('share/ubuntu-tweak/utapp/',
           [path for path in glob.glob('data/utapp/*')
            if os.path.isfile(path)]),
          ('share/ubuntu-tweak/utapp/icons',
           glob.glob('data/utapp/icons/*')),
          ('share/ubuntu-tweak/scripts/', glob.glob('data/scripts/*')),
          ('share/ubuntu-tweak/templates/', glob.glob('data/templates/*')),
          ('share/ubuntu-tweak/', ['data/script-worker', 'data/uturl', 'data/ubuntu-tweak-daemon']),
          ] + icon_files,
      license='GNU GPL',
      platforms='linux',
      test_suite='tests',
)
