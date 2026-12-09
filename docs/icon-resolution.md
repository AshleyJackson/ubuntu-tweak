# Icon Resolution and Fallbacks

Ubuntu Tweak runs with icon themes that may not contain names expected by this
older GTK application. `ubuntutweak/utils/icon.py` centralizes theme lookup so
missing names do not immediately produce failed GTK loads or empty module icons.

## Lookup order

For themed icons, the helper:

1. Adds bundled application icon directories to the default `Gtk.IconTheme`
   search path.
2. Maps known legacy names to semantic aliases.
3. Tries configured alternatives and generic theme names, checking
   `Gtk.IconTheme.has_icon()` before loading.
4. If a pixbuf is requested and no theme candidate loads, reads the bundled
   `data/pixmaps/common-logo.png` image and scales it to the requested size.

For an unrecognized name ending in `-symbolic`, the non-symbolic name is also
tried. This suffix rule is skipped when the icon has an explicit alias.

Current aliases are:

| Requested name | Alias candidates |
| --- | --- |
| `gtk-execute` | `system-run`, `application-x-executable` |
| `auth-sim-missing-symbolic` | `network-cellular` |
| `network-cellular-signal-ok-secure-symbolic` | `network-cellular-signal-excellent-symbolic`, `network-cellular` |
| `sysprof-disk` | `drive-harddisk` |

The caller-supplied `alter` name is followed by `image-missing` and
`application-x-executable` as generic candidates. Duplicate candidates are
removed.

## File and module icons

`get_from_file()` falls back to the same name-based helper when a file cannot
be decoded. Module PNG icons go through this safe path via
`TweakModule.get_pixbuf()` and `get_icon()`. This avoids a hard startup failure
when a bundled image cannot be decoded by the old runtime.

For name-based lookups, `only_path=True` returns a theme `IconInfo` when a
theme candidate exists. It does not turn the bundled PNG fallback into a theme
path.

## Adding or changing aliases

Add an alias only when it preserves the requested icon's meaning. Keep the
generic fallback usable for unknown or unavailable names, and test both
pixbuf-returning and path-returning callers when changing the helper.

The bundle smoke test exercises legacy names, a deliberately missing name, a
missing-name list, the bundled application icon, and a PNG file fallback. It
also rejects targeted GTK missing-icon warnings and icon-helper error logs.
See [Testing and nightly release flow](testing-and-release.md) and
[ADR-0006](adr/0006-semantic-icon-fallbacks.md).
