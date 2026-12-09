# Runtime and Host Compatibility

## Compatibility strategy

Ubuntu Tweak 0.8.8 depends on an older desktop stack, including Python 2.7,
PyGObject, GTK, WebKitGTK 1, and legacy Ubuntu settings services. The bundle
build uses Ubuntu 14.04 (Trusty) to provide compatible build-time packages and
typelibs. The Dockerfile builds CPython 2.7.18 and the bundle script copies the
application, Python environment, selected Python packages, typelibs, plugins,
and shared-library dependencies.

This approach keeps the legacy application runnable without porting it to
Python 3 or WebKit2. It does not make the artifact independent of the host.

## Host requirements

The bundle leaves core components to the host. In particular, it relies on a
compatible Linux x86-64 system, glibc, graphics and display infrastructure,
host X11/graphics driver components, and desktop/system services. Privileged
features additionally require system D-Bus and PolicyKit. The exact library
split is maintained in `build/docker/build-bundle.sh`; do not infer that every
library is bundled.

The `.run` file is a Makeself self-extracting archive. It extracts the bundle
and launches the bundled Python application. It is not a static ELF executable
or a container.

## Build and smoke-test environments

| Purpose | Environment |
| --- | --- |
| Build legacy dependencies | `ubuntu:14.04` |
| Bundled Python | CPython 2.7.18 |
| Automated modern-host smoke test | `ubuntu:24.04` by default |

The modern-host smoke test checks dependency imports, staged daemon install and
removal, system D-Bus activation, targeted icon fallbacks, fixed window
geometry, and a sustained GUI launch under Xvfb. Passing it demonstrates those
specific paths work in that test image; it does not prove full compatibility
with every desktop environment or distribution.

## Known limitations

- Root-only features remain unavailable until an administrator explicitly
  installs the daemon integration. The GUI should still be launched as the
  logged-in user.
- Trusty's older SVG rendering stack cannot render some modern icon themes.
  Ubuntu Tweak uses its own icon fallbacks where possible.
- Compiz settings require a compatible Compiz configuration backend to be
  installed.
- A successful Xvfb smoke test does not replace testing on a real desktop,
  display server, or supported system-service configuration.

For build commands and bundle contents, see [Docker bundle build](docker-bundle.md).
