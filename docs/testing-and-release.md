# Testing and Nightly Release Flow

## Local checks

For changes to the bundle scripts, check shell syntax and whitespace:

```bash
bash -n build/docker/build-bundle.sh \
  build/docker/install-bundle-daemon.sh \
  build/docker/smoke-test.sh
git diff --check
```

Run the Docker test suite, including the unit tests and a freshly built bundle
smoke test, with:

```bash
bash tests/run-docker-tests.sh
```

Build the artifact using the instructions in
[Docker bundle build](docker-bundle.md), then test the generated `.run`:

```bash
bash build/docker/smoke-test.sh dist/ubuntu-tweak.run ubuntu:24.04
```

The smoke test extracts and runs the self-extracting artifact itself. It checks
runtime imports; staged daemon install, repeated install, and removal; actual
system D-Bus activation; selected icon fallback paths; an 800×600 main-window
geometry; and a sustained GUI run under Xvfb. The default GUI run lasts 20
seconds. The headless unit runner skips the legacy interactive-navigation test
and the window widget test; the bundle smoke test checks actual startup and
geometry instead.

This is integration coverage for the listed paths, not a complete visual,
accessibility, or feature-level test of every Ubuntu desktop.

## Nightly workflow

`.github/workflows/nightly.yml` builds the bundle in the pinned Debian Bullseye
environment with Python 3.9. Scheduled runs proceed when there were commits in
the previous seven days; a manual workflow dispatch can also request a build.
The job then:

1. Builds the Python 3.9 builder image and runs the unit suite in Docker.
2. Builds the tarball and self-extracting `.run`.
3. Runs the modern-host smoke test against Ubuntu 24.04.
4. Generates SHA-256 files for both artifacts.
5. Publishes the artifacts and checksums to the nightly prerelease.

The smoke test runs before publication. Generated bundles belong in a release
or a local build directory, not in Git.

## Interpreting failures

- An import failure usually indicates a missing Python package, typelib, or
  native library in the bundle.
- A failed D-Bus introspection check indicates the service did not activate;
  the script captures direct-daemon diagnostics on failure.
- A geometry failure means the actual window did not appear at exactly
  800×600.
- Icon checks cover the names listed in the script. They do not promise that
  every icon in every host theme exists, and unrelated theme warnings may
  still appear.
- A GUI timeout is expected when the app remains alive for the configured
  duration; an early exit or traceback fails the smoke test.

See [ADR-0008](adr/0008-modern-host-smoke-test.md).
