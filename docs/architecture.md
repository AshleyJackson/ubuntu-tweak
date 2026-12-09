# Application Architecture

Ubuntu Tweak is a legacy GTK desktop application for changing desktop and
system settings. The current version is 0.8.8 and its application code targets
Python 2.7 and GTK 3. The single-file distribution bundles the old Python
runtime and application dependencies, while continuing to use selected host
desktop and system services.

## Application process

The `ubuntu-tweak` launcher starts the Python entry point. The main window is
constructed by `UbuntuTweakWindow` in `ubuntutweak/main.py` from
`data/ui/mainwindow.ui`. Its notebook hosts the Overview, Apps, Tweaks, Admins,
Janitor, Search, and wait pages. Feature modules are loaded as the user
navigates the application.

The main process runs as the logged-in user. The launcher rejects starting the
GUI as root. This keeps ordinary UI and user-session work out of the privileged
process.

## Settings and privileged work

Settings are accessed through the existing GSettings, GConf, and Compiz
backends. These are distinct from the single-file bundle mechanism. The app
also has a D-Bus proxy in `ubuntutweak/policykit/dbusproxy.py`. It connects to
the system bus name `com.ubuntu_tweak.daemon` at
`/com/ubuntu_tweak/daemon`.

When the optional daemon integration is installed, the system D-Bus service
starts the root-owned daemon. Privileged methods use PolicyKit authorization
checks in `ubuntutweak/backends/__init__.py`. The GUI itself remains unprivileged.
See [Privileged daemon installation and security](privileged-daemon.md) for the
installation paths and lifecycle.

## Distribution boundary

The legacy runtime is assembled in an Ubuntu 14.04 build environment. The
resulting tarball and Makeself `.run` contain the application, Python 2.7, and
selected dependencies. They are not a virtual machine or a statically linked
program: the host still provides fundamental Linux, graphics, display, and
system-service components. See [Runtime and host compatibility](compatibility.md)
and the [bundle guide](docker-bundle.md).

## Useful source locations

| Area | Source |
| --- | --- |
| Main window and page navigation | `ubuntutweak/main.py` |
| GTK Builder layout | `data/ui/mainwindow.ui` |
| Settings and backends | `ubuntutweak/backends/`, `ubuntutweak/settings/` |
| D-Bus client proxy | `ubuntutweak/policykit/dbusproxy.py` |
| Root daemon and its operations | `data/ubuntu-tweak-daemon`, `ubuntutweak/backends/daemon.py` |
| Icon theme lookup and fallback | `ubuntutweak/utils/icon.py` |
| Bundle build and smoke test | `build/docker/` |
