# ADR-0005: Install a Marked, Root-Owned Daemon Runtime Safely

- Status: Accepted

## Context

A daemon launched by system D-Bus must not execute from a user-writable
directory. The bundle is normally portable and may be stored in a location
that is writable by its user. Installation must also avoid silently replacing
unrelated system files.

## Decision

On explicit installation, copy the bundle to
`/opt/ubuntu-tweak-bundle`, mark the directory as managed by the bundle, and
install the D-Bus and PolicyKit files in their system locations. The installer
checks for symlinks, conflicting files, unsafe parent directories, and
unmanaged installation directories. Removal is limited to the marked
installation.

## Consequences

- The system service executes a root-owned copy rather than the user's
  downloaded bundle.
- Installation and removal require administrator privileges.
- Conflicts fail closed and require operator investigation instead of being
  overwritten.
- The integration is opt-in and separate from launching the desktop UI.
- The installer is not an automatic version-upgrade mechanism for an already
  installed daemon runtime.

## References

- [Privileged daemon installation and security](../privileged-daemon.md)
- `build/docker/install-bundle-daemon.sh`
- `build/docker/smoke-test.sh`
