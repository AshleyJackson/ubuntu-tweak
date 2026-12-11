# Architecture Decision Records

These ADRs describe implementation decisions reflected in the current code.
Accepted means the decision is implemented; it does not mean every limitation
has been eliminated.

| ADR | Decision |
| --- | --- |
| [0001](0001-bundle-legacy-python-runtime.md) | Keep the legacy Python runtime isolated in the bundle |
| [0002](0002-publish-tarball-and-self-extracting-artifact.md) | Publish updater and self-extracting artifacts |
| [0003](0003-unprivileged-gui-and-root-daemon.md) | Keep the GUI unprivileged and use a separate root daemon |
| [0004](0004-dbus-and-polkit-authorization.md) | Use system D-Bus and PolicyKit for privileged operations |
| [0005](0005-managed-daemon-installation.md) | Install a marked, root-owned daemon runtime safely |
| [0006](0006-semantic-icon-fallbacks.md) | Resolve missing icons through aliases and bundled artwork |
| [0007](0007-fixed-main-window-size.md) | Fix the main window at 1000×750 |
| [0008](0008-modern-host-smoke-test.md) | Smoke-test the actual bundle on a modern host before publishing |
| [0009](0009-python-3-9-runtime.md) | Make Python 3.9 the application and bundle minimum |

When a decision changes, add a new ADR that supersedes the earlier record.
Avoid rewriting an accepted ADR to make history appear different.
