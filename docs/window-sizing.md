# Main Window Sizing

The Ubuntu Tweak main window is intentionally fixed at **800×600** and is not
resizable.

The behavior is enforced in both places that affect GTK geometry:

- `UbuntuTweakWindow.__init__` in `ubuntutweak/main.py` calls
  `set_default_size(800, 600)` and `set_resizable(False)`.
- `data/ui/mainwindow.ui` sets the main window's `width_request` and
  `height_request` to 800 and 600. These are needed because GTK minimum-size
  requests can otherwise force a different geometry.

The main window no longer restores or saves its dimensions. Legacy
`TweakSettings` size helpers may remain in the codebase, but the main window
does not call them.

The bundle smoke test starts the application under Xvfb and checks the actual
X11 window geometry with `xwininfo`. It expects `800x600`, not just a matching
default-size setting. This policy applies to the main window; it does not set
the dimensions of dialogs.

See [ADR-0007](adr/0007-fixed-main-window-size.md).
