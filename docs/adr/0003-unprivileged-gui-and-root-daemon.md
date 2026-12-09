# ADR-0003: Keep the GUI Unprivileged and Use a Separate Root Daemon

- Status: Accepted

## Context

Some Ubuntu Tweak features modify system files or settings. Running the entire
GTK application as root would give all GUI code and its dependencies elevated
privileges, even when the user is only browsing settings.

## Decision

Run the GUI as the logged-in user. Provide an explicit `install-daemon`
operation that installs a separate root-owned daemon for system operations.
The normal GUI launcher refuses to run as root.

## Consequences

- Users can browse and use non-privileged functionality without installing the
  daemon.
- System-changing functionality requires an administrator to install the
  integration once.
- The privileged service has a narrower process boundary than a root GUI, but
  its D-Bus methods still require correct authorization checks.
- Installing the integration is an explicit system change.

## References

- [Privileged daemon installation and security](../privileged-daemon.md)
- `build/docker/build-bundle.sh`
- `build/docker/install-bundle-daemon.sh`
- `ubuntutweak/policykit/dbusproxy.py`
