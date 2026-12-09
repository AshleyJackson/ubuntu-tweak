"""Helpers for GTK tests that do not need a live daemon or update server."""

from gi.repository import Gtk

from ubuntutweak.main import UbuntuTweakWindow, proxy

Gtk.init([])


def create_window():
    old_preload = UbuntuTweakWindow.preload_proxy_cache
    old_update_check = UbuntuTweakWindow.check_for_updates
    UbuntuTweakWindow.preload_proxy_cache = lambda self: None
    UbuntuTweakWindow.check_for_updates = lambda self: None
    # Closing a test window must not ask a missing system daemon to exit.
    proxy.exit = lambda *args, **kwargs: None
    try:
        return UbuntuTweakWindow()
    finally:
        UbuntuTweakWindow.preload_proxy_cache = old_preload
        UbuntuTweakWindow.check_for_updates = old_update_check


def destroy_window(window):
    if window is not None:
        window.mainwindow.destroy()
