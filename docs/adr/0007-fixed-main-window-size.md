# ADR-0007: Fix the Main Window at 1000×750

- Status: Accepted

## Context

The main-window dimensions were explicitly set to a fixed 1000×750 size.
Persisting dimensions would conflict with that fixed-size behavior.

## Decision

Set the main window's default and requested dimensions to 1000×750, disable
resizing, and do not restore or save main-window dimensions.

## Consequences

- Users get a consistent 1000×750 main-window geometry.
- The main window cannot be resized to fit smaller displays or different
  preferences.
- GTK's requested minimum dimensions and the runtime default must remain in
  sync.
- The smoke test must validate actual window geometry, not only source values.

## References

- [Main window sizing](../window-sizing.md)
- `ubuntutweak/main.py`
- `data/ui/mainwindow.ui`
- `build/docker/smoke-test.sh`
