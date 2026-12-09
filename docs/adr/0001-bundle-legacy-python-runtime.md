# ADR-0001: Keep the Legacy Python Runtime Isolated in the Bundle

- Status: Accepted

## Context

Ubuntu Tweak 0.8.8 depends on Python 2.7 and legacy GTK/WebKit and Ubuntu
bindings. Modern build distributions no longer provide this complete runtime.
Porting the application to Python 3 or replacing those APIs is outside the
current bundle implementation.

## Decision

Build the application in an Ubuntu 14.04 environment and include CPython
2.7.18, the application, selected Python packages, typelibs, plugins, and
shared-library dependencies in the bundle. Leave core host components such as
glibc and the graphics/display stack to the host.

## Consequences

- The build remains reproducible against a compatible legacy package set.
- The artifact is larger and is not a VM, container, or fully static executable.
- Compatibility depends on the host components deliberately excluded from the
  bundle.
- This preserves the current application; it is not a Python 3 migration plan.

## References

- [Runtime and host compatibility](../compatibility.md)
- [Docker bundle build](../docker-bundle.md)
- `build/docker/Dockerfile.trusty`
- `build/docker/build-bundle.sh`
