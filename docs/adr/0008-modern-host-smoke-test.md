# ADR-0008: Smoke-Test the Bundle on a Modern Host

- Status: Accepted

## Context

The bundle is built with an old runtime, but users run it on newer host
distributions. Build success alone does not prove that the produced `.run`
extracts, imports its dependencies, activates its daemon, or opens its GUI.

## Decision

Before nightly publication, run the self-extracting `.run` in a clean Ubuntu
24.04 container. Exercise runtime imports, staged daemon lifecycle, system
D-Bus activation, targeted icon fallbacks, actual 800×600 X11 geometry, and a
20-second GUI run under Xvfb. Publish checksums only after the smoke test passes.

## Consequences

- Packaging and startup regressions are detected before nightly publication.
- The test uses container-installed host libraries and a virtual X server; it
  does not replace testing on a real desktop.
- The test covers explicit paths and icon names, not every setting or icon
  theme.
- The extra container test increases nightly build time.

## References

- [Testing and nightly release flow](../testing-and-release.md)
- `build/docker/smoke-test.sh`
- `.github/workflows/nightly.yml`
