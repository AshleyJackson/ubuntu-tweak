# Python 3.9 Test Suite

## Run the legacy unit tests in Docker

The app and bundle now target Python 3.9. The test image reuses the Debian
Bullseye builder environment so its GTK, D-Bus, apt, and Compiz bindings match
the Python 3.9 ABI. Debian Bullseye packages are read from a fixed Debian
snapshot because that release has left regular security support:

```bash
bash tests/run-docker-tests.sh
```

The script builds `build/docker/Dockerfile.py39`, builds `tests/Dockerfile`,
then runs the Python 3.9 test suite under Xvfb with isolated GSettings, GConf,
and home-directory fixtures. Full-app interactive navigation is kept out of
the headless unit run; the fresh-bundle smoke test exercises real GUI startup
and checks actual window geometry. The script builds the bundle and runs that
modern-host smoke test against the resulting `.run`. To reuse an already-built
builder image:

```bash
UBUNTU_TWEAK_TEST_SKIP_BUILDER_BUILD=1 \
  UBUNTU_TWEAK_TEST_BUILDER_IMAGE=ut-build:3.9 \
  bash tests/run-docker-tests.sh
```

The nightly workflow runs the unit suite after building the Python 3.9 builder
image, then runs `build/docker/smoke-test.sh` on its release `.run` artifact.
That smoke test covers imports, daemon install/activation, icon fallbacks,
window geometry, and GUI startup.

The unit suite also opens Desktop Recovery with a fake `gconftool-2` and stages
a normal `setup.py install` in a temporary directory. It checks the generated
desktop entry, PolicyKit policy, application icons, and gettext catalogues.

## Coverage boundary

The suite combines the existing Python unit tests with focused icon and window
regressions, plus the bundle smoke test in the release workflow. It does not
claim behavioral coverage of every private method or every desktop setting.
System-changing operations and interactions with real desktop services need
additional focused tests or manual validation.
