# ADR-0002: Publish Updater and Self-Extracting Artifacts

- Status: Accepted

## Context

The in-app updater expects a bundle archive, while users also need a directly
launchable single-file artifact. Neither format alone serves both workflows.

## Decision

Build both `ubuntu-tweak-bundle.tar.gz` and `ubuntu-tweak.run` from the same
assembled bundle directory. Keep the tarball for the updater and wrap that
directory as a Makeself archive for direct launch. Publish checksums alongside
both artifacts.

## Consequences

- Both entry points use the same bundled application and runtime.
- The `.run` file still extracts files and depends on host desktop and system
  services.
- CI must test the `.run` itself, not only an extracted directory or tarball.
- Artifact size and checksum publication are part of release operations.

## References

- [Docker bundle build](../docker-bundle.md)
- [Testing and nightly release flow](../testing-and-release.md)
- `build/docker/build-bundle.sh`
- `.github/workflows/nightly.yml`
