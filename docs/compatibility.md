# Runtime and Host Compatibility

## Python runtime

The new minimum runtime is CPython 3.9. The application source has been
converted from Python 2 syntax, and the single-file bundle carries CPython
3.9.25 plus native extensions built for the CPython 3.9 ABI. The builder uses
Debian Bullseye, whose system Python and extensions share that ABI.

Do not copy Python extension modules built for 3.8, 3.10, or another minor
version into the bundle. Rebuild them for the bundled interpreter.

## Host requirements

The bundle still relies on host Linux, glibc, graphics and display drivers,
system D-Bus, PolicyKit, the desktop GSettings schemas, and the shared MIME
database (`shared-mime-info`). It bundles the application's own schemas and
selected libraries and typelibs, but is not a virtual machine, container, or
static executable. The exact library split is maintained in
`build/docker/build-bundle.sh`.

The `.run` file is a Makeself self-extracting archive. It extracts the bundle
and launches the bundled Python application.

## Build and smoke-test environments

| Purpose | Environment |
| --- | --- |
| Build Python 3.9 and matching native extensions | Debian Bullseye snapshot |
| Bundled interpreter | CPython 3.9.25 |
| Modern-host integration smoke test | Ubuntu 24.04 by default |

The smoke test checks imports, staged daemon install/removal, system D-Bus
activation, Wayland and X11 startup, WebKit JavaScript, selected icon
fallbacks, actual 1000×750 window geometry, and a sustained GUI launch.
Passing it covers those paths in that container; it does not prove
compatibility with every Linux desktop.

## Optional desktop integrations

- Root-only features remain unavailable until an administrator explicitly
  installs the daemon integration. Launch the GUI as the logged-in user.
- Unity-specific settings require the matching Unity schemas and Compiz plugin
  backend. When they are missing, the corresponding controls are omitted.
- The Apps catalog now uses WebKit2. If the WebKit2 typelib is unavailable,
  the catalog shows an unavailable notice; the rest of the app can still run.
- The Debian Bullseye build does not bundle aptdaemon, so package
  install/remove/refresh actions are unavailable in this bundle.

## Security support

Python 3.9 reached the end of upstream security support in October 2025.
Python 3.9.25 is therefore an explicit compatibility floor, not a claim that
the interpreter receives security updates. Revisit this minimum when the app
can move to a maintained Python release.

For build commands and bundle contents, see [Docker bundle build](docker-bundle.md).
