import os
import glob
import logging

from gi.repository import Gtk, Gdk, Gio, GdkPixbuf

log = logging.getLogger("utils.icon")

icontheme = Gtk.IconTheme.get_default()
if icontheme:
    icontheme.append_search_path('/usr/share/ccsm/icons')

DEFAULT_SIZE = 24
_fallback_icon_theme = None

ICON_ALIASES = {
    'gtk-execute': ('system-run', 'application-x-executable'),
    'auth-sim-missing-symbolic': ('network-cellular',),
    'network-cellular-signal-ok-secure-symbolic': (
        'network-cellular-signal-excellent-symbolic', 'network-cellular'),
    'sysprof-disk': ('drive-harddisk',),
}


def _append_app_icon_paths():
    global _fallback_icon_theme
    if not icontheme or _fallback_icon_theme is icontheme:
        return
    try:
        from ubuntutweak.common.consts import DATA_DIR
        for icon_dir in glob.glob(os.path.join(DATA_DIR, 'icons', '*', 'apps')):
            if os.path.isdir(icon_dir):
                icontheme.append_search_path(icon_dir)
    except Exception as e:
        log.debug('Unable to add bundled icon search paths: %s' % e)
    _fallback_icon_theme = icontheme


def _icon_candidates(name, alter):
    aliases = ICON_ALIASES.get(name, ())
    candidates = list(aliases) if aliases else [name]
    if name and name.endswith('-symbolic') and not aliases:
        candidates.append(name[:-9])
    candidates.extend((alter, 'image-missing', 'application-x-executable'))

    seen = set()
    for candidate in candidates:
        if candidate and candidate not in seen:
            seen.add(candidate)
            yield candidate


def _lookup_icon_info(name, size):
    if not icontheme:
        return None
    try:
        if not icontheme.has_icon(name):
            return None
        return icontheme.lookup_icon(
            name, size, Gtk.IconLookupFlags.USE_BUILTIN)
    except Exception:
        return None


def _load_theme_icon(name, size):
    icon_info = _lookup_icon_info(name, size)
    if icon_info:
        try:
            return icon_info.load_icon()
        except Exception:
            pass
    return None


def get_from_name(name='gtk-execute',
                  alter='application-x-executable',
                  size=DEFAULT_SIZE,
                  force_reload=False,
                  only_path=False):
    global icontheme
    if force_reload or icontheme is None:
        icontheme = Gtk.IconTheme.get_default()
    _append_app_icon_paths()

    candidates = list(_icon_candidates(name, alter))

    if only_path:
        for candidate in candidates:
            icon_info = _lookup_icon_info(candidate, size)
            if icon_info:
                return icon_info
        return None

    pixbuf = None
    for candidate in candidates:
        pixbuf = _load_theme_icon(candidate, size)
        if pixbuf:
            break

    if not pixbuf:
        try:
            from ubuntutweak.common.consts import DATA_DIR
            fallback_path = os.path.join(DATA_DIR, 'pixmaps', 'common-logo.png')
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(
                fallback_path, size, size)
        except Exception as e:
            log.error('Could not load the bundled fallback icon: %s' % e)
            return None

    if pixbuf.get_width() != size or pixbuf.get_height() != size:
        return pixbuf.scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR)

    return pixbuf

def get_from_list(list, size=DEFAULT_SIZE, only_path=False):
    _append_app_icon_paths()
    for name in list:
        if only_path:
            icon_info = _lookup_icon_info(name, size)
            if icon_info:
                return icon_info
        else:
            pixbuf = _load_theme_icon(name, size)
            if pixbuf:
                return pixbuf
    return get_from_name('application-x-executable', size=size,
                         only_path=only_path)

def get_from_mime_type(mime, size=DEFAULT_SIZE):
    try:
        gicon = Gio.content_type_get_icon(mime)

        return get_from_list(gicon.get_names(), size=size)
    except Exception as e:
        log.error('get_from_mime_type failed: %s' % e)
        return get_from_name(size=size)

    return pixbuf

def get_from_file(file, size=DEFAULT_SIZE, only_path=False):
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_size(file, size, size)
    except Exception as e:
        log.debug('get_from_file failed, using the fallback icon: %s' % e)
        return get_from_name(size=size, only_path=only_path)

def get_from_app(app, size=DEFAULT_SIZE):
    try:
        gicon = app.get_icon()
        pixbuf = None

        if gicon:
            if isinstance(gicon, Gio.ThemedIcon):
                return get_from_list(gicon.get_names(), size=size)
            elif isinstance(gicon, Gio.FileIcon):
                file = app.get_icon().get_file().get_path()
                return get_from_file(file, size)
        if not pixbuf:
            return get_from_name('application-x-executable', size=size)
    except Exception as e:
        log.error('get_from_app failed: %s' % e)
        return get_from_name(size=size)

def guess_from_path(filepath, size=DEFAULT_SIZE):
    if os.path.isdir(filepath):
        return get_from_name('folder', size)

    try:
        with open(filepath, 'rb') as stream:
            header = stream.read(10)
        mime_type, result = Gio.content_type_guess(filepath, header)
        return get_from_mime_type(mime_type, size)
    except Exception as e:
        log.error('guess_from_path failed: %s' % e)
        return get_from_name(size=size)

if __name__ == '__main__':
    print(get_from_name('ok', alter='ko'))
