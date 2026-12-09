# Test Suite

## Run the legacy unit tests in Docker

The application targets Python 2.7 and GTK 3. The test image reuses the
Trusty-compatible builder environment instead of requiring those obsolete
packages on the host:

```bash
bash tests/run-docker-tests.sh
```

The script builds `build/docker/Dockerfile.trusty`, builds `tests/Dockerfile`,
then runs the Python 2 test suite under Xvfb with isolated GSettings, GConf,
and home-directory fixtures. Interactive module navigation is kept out of the
headless unit run; the fresh-bundle smoke test exercises real GUI startup and
checks actual window geometry. The script builds the bundle and runs that
modern-host smoke test against the resulting `.run`. To reuse an already-built
builder image:

```bash
UBUNTU_TWEAK_TEST_SKIP_BUILDER_BUILD=1 \
  UBUNTU_TWEAK_TEST_BUILDER_IMAGE=ut-build:14.04 \
  bash tests/run-docker-tests.sh
```

The nightly workflow runs the unit suite after building the Trusty builder
image, then runs `build/docker/smoke-test.sh` on its release `.run` artifact.
That smoke test covers imports, daemon install/activation, icon fallbacks,
window geometry, and GUI startup.

## Coverage boundary

The suite combines the existing Python unit tests with focused icon and window
regressions, plus the bundle smoke test in the release workflow. It does not
claim behavioral coverage of every private method or every desktop setting.
System-changing operations and interactions with real desktop services need
additional focused tests or manual validation.
