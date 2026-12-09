"""Helpers for GTK tests that do not need a live daemon or update server."""

import dbus.mainloop.glib
from gi.repository import Gdk, GObject, Gtk

Gdk.threads_init()
GObject.threads_init()
dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
dbus.mainloop.glib.threads_init()

Gtk.init([])

from ubuntutweak.main import UbuntuTweakWindow, proxy


class _NoopSplashWindow(object):
    def destroy(self):
        pass


def _unwrap_post_ui_lock(function):
    closure = dict(zip(function.func_code.co_freevars, function.func_closure))
    return closure['func'].cell_contents


def create_window():
    old_preload = UbuntuTweakWindow.preload_proxy_cache
    old_update_check = UbuntuTweakWindow.check_for_updates
    old_load_module = UbuntuTweakWindow._load_module
    old_main_quit = Gtk.main_quit
    UbuntuTweakWindow.preload_proxy_cache = lambda self: None
    UbuntuTweakWindow.check_for_updates = lambda self: None
    UbuntuTweakWindow._load_module = _unwrap_post_ui_lock(old_load_module)
    Gtk.main_quit = lambda: None
    # Closing a test window must not ask a missing system daemon to exit.
    proxy.exit = lambda *args, **kwargs: None
    try:
        window = UbuntuTweakWindow(splash_window=_NoopSplashWindow())
        window._test_old_main_quit = old_main_quit
        window._test_old_load_module = old_load_module
        return window
    except:
        UbuntuTweakWindow._load_module = old_load_module
        Gtk.main_quit = old_main_quit
        raise
    finally:
        UbuntuTweakWindow.preload_proxy_cache = old_preload
        UbuntuTweakWindow.check_for_updates = old_update_check


def destroy_window(window):
    if window is not None:
        window.mainwindow.destroy()
        UbuntuTweakWindow._load_module = window._test_old_load_module
        Gtk.main_quit = window._test_old_main_quit
