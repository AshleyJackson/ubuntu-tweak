# Docker Bundle Build

For the broader application architecture, host compatibility, privileged
daemon, and validation details, see the [documentation index](README.md).

## Goal

Build Ubuntu Tweak 0.8.8 with Python 2 in an Ubuntu 14.04 Docker environment. The build produces the updater-compatible `ubuntu-tweak-bundle.tar.gz` and a self-extracting `ubuntu-tweak.run` single-file launcher. The `.run` contains the same bundled Python/runtime/app assets and libraries, but still relies on compatible Linux host fundamentals and desktop/system services for full functionality.

## Why Ubuntu 14.04

Ubuntu Tweak 0.8.8 targets the old Ubuntu/Python 2 desktop stack. A Trusty-era environment provides the closest match for:

- Python 2.7 + `python-gi` / `python-dbus` / `python-apt`
- WebKitGTK 1 / libsoup2 GI typelibs (`gi.repository.WebKit`)
- Legacy packaging/runtime assumptions

Modern noble lacks the needed Python 2 GI/apt stack and has WebKit2 API/namespace differences.

## Files

- `build/docker/Dockerfile.trusty` - base image, deps (including Makeself), pyenv CPython 2.7.18, venv, source copy, setup.py install attempt.
- `build/docker/build-bundle.sh` - assembles the bundle directory, daemon wrapper, tarball, and self-extracting `.run`.
- `build/docker/install-bundle-daemon.sh` - installs or removes the root-owned D-Bus/polkit integration.
- `build/docker/smoke-test.sh` - extracts either artifact in a clean container, imports dependencies, and launches it under Xvfb.

## Dockerfile summary

Base: `ubuntu:14.04`

Key steps:
1. Switch APT to `archive.ubuntu.com` for Trusty (EOL); remove ESM sources.
2. Install build deps, Python build deps, GTK/GI/WebKit/Soup typelibs, dbus/apt/python bindings, xvfb/dbus-x11, `python-distutils-extra`, and Makeself.
3. Install pyenv; build CPython 2.7.18 with `--enable-shared`.
4. Create `/opt/venv`, upgrade pip/setuptools/wheel (Py2-compatible pins), install virtualenv.
5. Copy source to `/src`.
6. Attempt `python setup.py install --prefix=/opt/bundle-root/usr` (DistUtilsExtra/setup quirks possible).

## Bundle layout

`build-bundle.sh` creates:

```text
ubuntu-tweak-bundle/
├── bin/
│   ├── ubuntu-tweak             # GUI launcher and daemon install/remove commands
│   ├── ubuntu-tweak-daemon      # root daemon launcher
│   ├── ubuntu-tweak-shell       # diagnostic Python shell
│   └── daemon-integration      # system integration installer
├── app/                         # application package, data, and entry point
├── pyenv/2.7.18/                # bundled CPython
├── venv/                        # bundled virtual environment
├── sys-python/                  # selected system Python packages and helpers
├── usr/                         # typelibs, schemas, plugins, and policy template
├── lib64/                       # selected shared-library dependencies
├── libexec/                     # launcher environment and helper tools
├── lib/, share/, python/, env/  # additional directories created by the bundler
├── build-info.json
└── BUILD_INFO.txt
```

## Launcher environment

`bin/ubuntu-tweak` sources `libexec/env.sh`, then starts the bundled Python
interpreter from `app/`. The environment points Python and GI at bundled
packages and typelibs, sets the schema and data directories, selects bundled
GIO and pixbuf plugins, and prepends selected libraries for the app process.
The launcher preserves the original host library and Python variables so
`sys-python/sitecustomize.py` can restore them for subprocesses. Do not copy
the old environment into external helper processes; the loader settings are
specific to the bundled application.

Running from `app/` makes `ubuntutweak.common.consts` detect source mode and use
`app/data` as `DATA_DIR`.

## Build commands

### Build artifacts

Build the builder image and artifacts from the repository root:

```bash
docker build -f build/docker/Dockerfile.trusty -t ut-build:14.04 .
mkdir -p dist
docker run --rm --ulimit nofile=1024:1024 \
  -v "$PWD/build/docker/build-bundle.sh:/build-bundle.sh:ro" \
  -v "$PWD/dist:/out" \
  -e BUNDLE_NAME=ubuntu-tweak-bundle \
  -e BINARY_NAME=ubuntu-tweak \
  ut-build:14.04 bash -lc 'bash /build-bundle.sh /out'
```

This writes `dist/ubuntu-tweak-bundle.tar.gz` for the in-app updater and `dist/ubuntu-tweak.run` as the single-file launcher. Run the smoke test against the single-file artifact before distributing it:

```bash
bash build/docker/smoke-test.sh dist/ubuntu-tweak.run ubuntu:24.04
```

### Enable privileged features

The single-file app remains portable by default. To enable system-changing features, install the root daemon and D-Bus/polkit service files once:

```bash
sudo dist/ubuntu-tweak.run install-daemon
```

Then launch the app normally, without `sudo`. To remove the integration later:

```bash
sudo dist/ubuntu-tweak.run remove-daemon
```

The installer copies a root-owned runtime to `/opt/ubuntu-tweak-bundle`, registers the system D-Bus service and polkit policy, and reloads D-Bus. It refuses to overwrite unrelated files or an unmanaged installation directory.

## Smoke test

`build/docker/smoke-test.sh` validates either the generated tarball or `.run`; the build command above shows the single-file invocation.

The smoke test reports each checked stage and ends with
`=== [smoke] OK: app ran 20s with no traceback` when the default GUI run
passes.

## Update/Sentry build metadata

`build-bundle.sh` writes `build-info.json` into bundle root and `app/build-info.json` (version, channel, commit, build date, update repo, sentry_dsn placeholder).

Control with env vars:
- `UPDATE_CHANNEL=stable|nightly`
- `UPDATE_REPO=owner/repo`
- `BUILD_COMMIT=<sha>`
- runtime override: `UBUNTU_TWEAK_SENTRY_DSN=<dsn>` (or GSettings `com.ubuntu-tweak.tweak.sentry-dsn`)

## Known build caveats

- **DistUtilsExtra/setup.py quirks**: `setup.cfg` has `build.i18n=True`, which only works when setuptools can see the DistUtilsExtra `build` entry point. The pyenv venv cannot, so it fails with `command 'build' has no such option 'i18n'`. The Dockerfile runs `setup.py install` with Trusty's `/usr/bin/python2.7` (plus `python-setuptools`, `python-distutils-extra`, `intltool`, `gettext`) instead.
- **Open-file limit hang**: on hosts where containerd runs with `LimitNOFILE=infinity`, containers get ~1e9 fds and Python 2.7's `subprocess(close_fds=True)` spins closing them (seen as apt hanging at `Setting up python2.7-minimal`). The Dockerfile `SHELL` runs `ulimit -n 1024` for every step; use `docker run --ulimit nofile=1024:1024` for containers.
- **Debug builds**: `docker build --progress=plain --build-arg BUILD_DEBUG=1 ...` adds verbose pyenv compiler, apt and pip output. Every step is traced with `set -x` and prints `=== [step]`/`=== [fail]` markers. In GitHub Actions, run the workflow manually with `build_debug` enabled.
- **Archive availability**: Trusty EOL mirrors can change; Dockerfile currently uses `archive.ubuntu.com` after checking availability.
- **Library bundling**: `build-bundle.sh` copies all of Trusty's `dist-packages` (minus packaging tools) and the `ldd` closure of every bundled ELF plus each typelib's shared library. glibc, the GL/DRM stack, core libX11/libxcb, fontconfig/freetype and libstdc++ are left to the host. Trusty's pixbuf loaders and GIO modules are shipped and selected via env vars; `sys-python/sitecustomize.py` restores the host `LD_LIBRARY_PATH` for programs the app spawns.
- **Modern-host smoke test**: `build/docker/smoke-test.sh <tarball|binary.run> [image]` extracts the artifact in a clean distro container (default `ubuntu:24.04`), imports runtime modules, tests staged daemon install/reinstall/removal, activates the root daemon over system D-Bus, and runs the GUI under Xvfb for 20s. It fails on activation errors, tracebacks, or an early exit. For `.run`, it also launches the self-extracting artifact itself. The nightly workflow runs it before publishing.
- **Known runtime limits**: root-only features are unavailable until `install-daemon` is run once with administrator privileges. Modern SVG icon themes cannot be rendered by Trusty's librsvg, so no SVG loader is shipped and the app's own icons are used. Compiz settings are skipped when no compizconfig backend is installed.
- **Large artifact**: the tarball and self-extracting `.run` are large; keep generated artifacts out of Git.
- **Updater security**: GitHub updater refuses install when `ubuntu-tweak-bundle.tar.gz.sha256` is missing; publish checksum assets with releases.
- **Single-file format**: `.run` is a Makeself self-extracting shell archive, not a statically linked ELF. It extracts to a temporary directory and runs the bundled launcher; GTK, D-Bus, display server, and system integration still depend on the host.
