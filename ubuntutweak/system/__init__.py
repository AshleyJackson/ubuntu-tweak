import os
import platform

from ubuntutweak.common.consts import APP, PKG_VERSION

def get_distro():
    '''Return a readable distribution name on Python 3.9 and later.'''
    release = {}
    try:
        with open('/etc/os-release') as os_release:
            for line in os_release:
                if '=' in line:
                    key, value = line.rstrip().split('=', 1)
                    release[key] = value.strip('"')
    except IOError:
        return platform.system()

    return ' '.join(value for value in (
        release.get('NAME', release.get('ID', '')),
        release.get('VERSION_ID', ''),
        release.get('VERSION_CODENAME', '')) if value)

def get_codename():
    try:
        codename = os.popen('lsb_release -cs').read().strip()
        if codename in ['karmic', 'helena', 'Helena']:
            return 'karmic'
        elif codename in ['lucid', 'isadora', 'Isadora']:
            return 'lucid'
        elif codename in ['maverick', 'julia']:
            return 'maverick'
        elif codename in ['natty', 'katya']:
            return 'natty'
        elif codename in ['oneiric', 'lisa']:
            return 'oneiric'
        elif codename in ['precise', 'maya', 'Maya']:
            return 'precise'
        return codename
    except:
        pass
    return ''

def get_desktop():
    '''
    ubuntu
    ubuntu-2d
    gnome-classic
    gnome-shell
    '''
    return os.getenv('DESKTOP_SESSION')

def get_desktop_fullname():
    desktop_dict = {'ubuntu': 'Unity',
                    'ubuntu-2d': 'Unity 2D',
                    'gnome': 'GNOME Shell',
                    'gnome-classic': _('GNOME Classic'),
                    'gnome-shell': 'GNOME Shell',
                    'gnome-fallback': _('GNOME Fallback'),
                    'gnome-fallback-compiz': _('GNOME Fallback'),
                    'pantheon': 'elementary OS (Luna)',
                    'Lubutu': 'LXDE',
                    }

    desktop = get_desktop()

    if desktop in desktop_dict:
        return desktop_dict[desktop]
    else:
        if desktop:
            return _('Unknown (%s)') % desktop
        else:
            return _('Unknown')

def get_app():
    '''Ubuntu Tweak 0.5.x'''
    return " ".join([APP, PKG_VERSION])

DISTRO = get_distro()
CODENAME = get_codename()
DESKTOP = get_desktop()
DESKTOP_FULLNAME = get_desktop_fullname()
APP = get_app()
UBUNTU_CODENAMES = ('dapper', 'edgy', 'feisty',
                    'gutsy', 'hardy', 'intrepid',
                    'jaunty', 'karmic', 'lucid',
                    'maverick', 'natty', 'oneiric',
                    'precise', 'quantal', 'raring', 'saucy')

def is_supported(codename=CODENAME):
    return codename in ('precise', 'quantal', 'raring', 'saucy', 'trusty')


if __name__ == '__main__':
    print('DISTRO: ', DISTRO)
    print('CODENAME: ', CODENAME)
    print('DESKTOP: ', DESKTOP)
    print('DESKTOP_FULLNAME: ', DESKTOP_FULLNAME)
    print('DESKTOP_VERSION: ', DESKTOP_VERSION)
    print('APP: ', APP)
