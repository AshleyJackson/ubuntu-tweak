# Privileged Daemon

The desktop application performs ordinary UI work as the logged-in user.
System-changing operations are handled by a separate root-owned daemon reached
over the system D-Bus. Installing the portable bundle alone does not install
or enable this integration.

## Install and remove

Run these commands from an administrator-controlled terminal:

```bash
sudo /path/to/ubuntu-tweak.run install-daemon
sudo /path/to/ubuntu-tweak.run remove-daemon
```

After installation, start Ubuntu Tweak normally, without `sudo`. The bundle
launcher rejects running the GUI as root.

The installer places a root-owned copy of the bundle at
`/opt/ubuntu-tweak-bundle` and registers:

| Purpose | Installed path |
| --- | --- |
| D-Bus system policy | `/etc/dbus-1/system.d/ubuntu-tweak-daemon.conf` |
| D-Bus activation service | `/usr/share/dbus-1/system-services/com.ubuntu_tweak.daemon.service` |
| PolicyKit actions | `/usr/share/polkit-1/actions/com.ubuntu-tweak.daemon.policy` |
| Daemon runtime | `/opt/ubuntu-tweak-bundle` |

The system D-Bus service starts `com.ubuntu_tweak.daemon` as root on demand.
The daemon uses the system bus object path `/com/ubuntu_tweak/daemon`.

## Authorization

The D-Bus policy allows local clients to address the daemon interface, but
privileged operations use PolicyKit action checks in
`ubuntutweak/backends/__init__.py`. The action policy currently defines
`com.ubuntu-tweak.daemon.tweak`, `.clean`, and `.edit-sources`. Their defaults
require administrator authentication, with an authorization cache for active
sessions.

These are local system-bus operations, not a network service. Do not replace
the per-operation authorization checks with a broader rule that allows
untrusted callers to perform privileged actions.

## Installer safeguards

`build/docker/install-bundle-daemon.sh` validates its inputs and target paths.
It refuses symlinked service files, mismatched existing files, unsafe system
directories, and an existing daemon directory without the bundle's ownership
marker. On a real system it installs the copied runtime as root and removes
group/other write access and special permission bits.

The smoke test uses `UT_INSTALL_TEST_ROOT` to stage installation under a
temporary directory. That variable is for test isolation; it is not an
alternative production install location.

Installation is opt-in and is not performed by launching the GUI. Removing the
integration deletes the managed runtime and its service and policy files. If
system D-Bus cannot reload its configuration, the installer prints a warning;
restart D-Bus or reboot to load the service configuration.

## Troubleshooting

- If advanced features report that the daemon is unavailable, verify that
  `install-daemon` completed successfully, then restart the GUI.
- Inspect the installed service definition and confirm its `Exec` path points
  into `/opt/ubuntu-tweak-bundle`.
- Check that system D-Bus and PolicyKit are running.
- To remove a managed integration, use `remove-daemon` from the same bundle
  format. The installer deliberately refuses to remove an unmarked or
  conflicting installation.

See [ADR-0003](adr/0003-unprivileged-gui-and-root-daemon.md),
[ADR-0004](adr/0004-dbus-and-polkit-authorization.md), and
[ADR-0005](adr/0005-managed-daemon-installation.md).
