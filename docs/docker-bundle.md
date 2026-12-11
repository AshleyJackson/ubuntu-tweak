# Python 3.9 Docker Bundle

Build Ubuntu Tweak 0.8.8 as a Python 3.9 GTK application. The build produces
the updater-compatible `ubuntu-tweak-bundle.tar.gz` and a self-extracting
`ubuntu-tweak.run`. These packages bundle Python and compatible native
extensions, but still use host Linux, graphics, display, D-Bus, and PolicyKit
services.

## Builder image

`build/docker/Dockerfile.py39` uses Debian Bullseye because its native
PyGObject, D-Bus, apt, GConf, and CompizConfig extensions use the CPython 3.9
ABI. It builds CPython 3.9.25 with pyenv and bundles the matching system
`dist-packages` tree.

The builder's APT sources are pinned to the Debian snapshot dated
`2026-08-01`, so package versions and native-extension ABI inputs stay
reproducible after Bullseye leaves regular mirrors. Update that snapshot only
when intentionally refreshing the bundled native stack.

## Bundle layout

`build/docker/build-bundle.sh` creates:

```text
ubuntu-tweak-bundle/
├── bin/                         # application, daemon, and diagnostic launchers
├── app/                         # application source and data
├── pyenv/3.9.25/                # bundled CPython
├── sys-python/                  # Python 3.9-compatible system packages
├── usr/                         # typelibs, schemas, GTK/GIO plugins
├── lib64/                       # selected shared-library dependencies
├── libexec/                     # environment setup and helper tools
└── build-info.json
```

The launcher places the bundle's `sys-python` and app paths on `PYTHONPATH`,
sets GI typelib and schema paths, and prepends selected shared libraries only
for the app process. `sitecustomize.py` restores host library settings for
subprocesses.

## Build and smoke-test

From the repository root:

```bash
docker build -f build/docker/Dockerfile.py39 -t ut-build:3.9 .
mkdir -p dist
docker run --rm --user "$(id -u):$(id -g)" --ulimit nofile=1024:1024 \
  -v "$PWD/build/docker/build-bundle.sh:/build-bundle.sh:ro" \
  -v "$PWD/dist:/out" \
  -e BUNDLE_NAME=ubuntu-tweak-bundle \
  -e BINARY_NAME=ubuntu-tweak \
  ut-build:3.9 bash -lc 'bash /build-bundle.sh /out'
bash build/docker/smoke-test.sh dist/ubuntu-tweak.run ubuntu:24.04
```

The bundle builder runs as the calling user so generated files in `dist/` can
be cleaned up without root-owned artifacts. The smoke test extracts and launches
the actual `.run` in Ubuntu 24.04. It checks Python imports, daemon lifecycle
and D-Bus activation, icon fallbacks, 1000×750 geometry, and sustained GUI
startup.

The full local suite also runs unit tests, builds the artifact, and smoke-tests
it:

```bash
bash tests/run-docker-tests.sh
```

## Privileged features

The bundle is portable by default. Enable system-changing features once from
an administrator-controlled terminal:

```bash
sudo dist/ubuntu-tweak.run install-daemon
```

Then launch the GUI normally, without `sudo`. Remove the integration later with:

```bash
sudo dist/ubuntu-tweak.run remove-daemon
```

The installer copies a root-owned runtime to `/opt/ubuntu-tweak-bundle` and
registers the system D-Bus service and PolicyKit policy. It refuses to
overwrite unrelated files or an unmanaged installation.

## Compatibility limits

- The app and bundle target Python 3.9.25. The builder pins Debian Bullseye's
  matching extension ABI; do not swap in native extensions built for another
  Python minor version.
- Unity-specific controls require Unity's schema and the matching Compiz
  plugin backend on the host. When those are absent, the controls are omitted.
- The Apps catalog uses WebKit2. It shows an unavailable notice when that
  typelib is not installed; the rest of the application remains usable.
- The Debian builder does not package aptdaemon. Package installation,
  removal, and refresh operations are therefore unavailable in this bundle;
  other settings and the privileged daemon continue to work.
- The `.run` file is a Makeself archive, not a static ELF executable or a
  container.

See [Runtime and host compatibility](compatibility.md),
[Privileged daemon installation](privileged-daemon.md), and
[Testing and weekly release flow](testing-and-release.md).
