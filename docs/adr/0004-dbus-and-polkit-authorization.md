# ADR-0004: Use System D-Bus and PolicyKit for Privileged Operations

- Status: Accepted

## Context

The unprivileged desktop process needs a controlled way to request system
operations from the separate root daemon. The service must be discoverable by
the system and operations must be authorized by the active system policy.

## Decision

Expose the daemon as `com.ubuntu_tweak.daemon` on the system D-Bus. Register it
for D-Bus activation as root and use PolicyKit action checks for privileged
operations. The current policy defines separate actions for tweaks, cleanup,
and editing software sources.

## Consequences

- The GUI can invoke daemon methods without running as root.
- Authentication follows PolicyKit policy instead of a broad root GUI session.
- Every privileged method must continue to check the appropriate action.
- Local D-Bus reachability alone must not be treated as authorization.

## References

- [Privileged daemon installation and security](../privileged-daemon.md)
- `data/ubuntu-tweak-daemon.conf`
- `data/com.ubuntu_tweak.daemon.service`
- `data/com.ubuntu-tweak.daemon.policy.in`
- `ubuntutweak/backends/__init__.py`
- `ubuntutweak/backends/daemon.py`
