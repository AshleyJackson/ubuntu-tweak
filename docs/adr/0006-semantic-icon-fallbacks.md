# ADR-0006: Resolve Missing Icons Through Semantic Aliases and Bundled Artwork

- Status: Accepted

## Context

The legacy application requests icon names that are absent from some modern
themes. Loading each missing name directly can emit GTK warnings, and a few
bundled module images are not readable by the old pixbuf stack.

## Decision

Centralize icon resolution in `ubuntutweak/utils/icon.py`. Map known legacy
names to semantically similar theme names, check theme membership before
loading, add the app's bundled icon directories to the search path, and use
the bundled common logo as a final pixbuf fallback. Failed file loads use the
same fallback path.

## Consequences

- Known missing legacy names still produce usable artwork without requesting
  absent theme icons.
- Unknown names have a generic fallback rather than guaranteed semantic
  equivalence.
- Path-only lookups return a theme path when one exists; the pixbuf fallback
  is not a theme path.
- Alias changes should be covered by the bundle icon smoke checks.

## References

- [Icon resolution and fallbacks](../icon-resolution.md)
- `ubuntutweak/utils/icon.py`
- `ubuntutweak/modules/__init__.py`
- `build/docker/smoke-test.sh`
