# ADR-0009: Make Python 3.9 the Application and Bundle Minimum

- Status: Accepted

## Context

Ubuntu Tweak 0.8.8 used Python 2.7 and several legacy desktop bindings.
Continuing to bundle Python 2 prevents use of Python 3 bindings. The app also
needs to run on modern Debian and Ubuntu hosts where some optional Unity
schemas, Compiz plugins, or old WebKitGTK APIs are absent.

## Decision

Port the application sources and tests to Python 3 and bundle CPython 3.9.25
using pyenv. Build native Python dependencies against Debian Bullseye's Python
3.9 ABI, replace WebKitGTK 1 usage with WebKit2, and run the unit and bundle
smoke suites in that environment. Keep desktop integrations optional when the
host no longer provides their required schema or API.

## Consequences

- Source, tests, bundle launchers, and CI use Python 3 syntax and APIs.
- Native Python extensions must match Python 3.9's ABI.
- The Apps catalog uses WebKit2 and is unavailable when that typelib is absent.
- Unity and Compiz controls are shown only when the matching schema/plugin is
  present.
- Package install/remove/refresh actions are unavailable in this bundle because
  Debian Bullseye no longer supplies aptdaemon.
- Python 3.9 itself is past upstream security support; this minimum is an
  explicit compatibility requirement and should be revisited separately.

## References

- [Runtime and host compatibility](../compatibility.md)
- [Docker bundle build](../docker-bundle.md)
- `build/docker/Dockerfile.py39`
- `build/docker/build-bundle.sh`
- `.github/workflows/nightly.yml`
