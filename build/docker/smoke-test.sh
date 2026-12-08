#!/usr/bin/env bash
# Run a bundle tarball on a clean, modern distro the way an end user would:
# extract, import the app's dependencies, then launch the GUI under Xvfb and
# fail on any traceback or early exit.
set -uo pipefail
TARBALL=${1:?usage: smoke-test.sh <bundle.tar.gz|tar.xz> [host-image]}
HOST_IMAGE=${2:-ubuntu:24.04}
SECONDS_ALIVE=${SMOKE_SECONDS:-20}

docker run --rm -i -v "$(readlink -f "$TARBALL"):/tmp/bundle:ro" -e SECONDS_ALIVE="$SECONDS_ALIVE" "$HOST_IMAGE" bash -s <<'INNER'
set -uo pipefail
echo "=== [smoke] host: $(. /etc/os-release; echo "$PRETTY_NAME")"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null && apt-get install -y -qq --no-install-recommends xvfb xauth dbus dbus-x11 xz-utils lsb-release \
  libgl1 libegl1 libx11-6 libx11-xcb1 libxcb1 libfontconfig1 libfreetype6 fonts-dejavu-core >/dev/null || { echo "=== [fail] could not install test deps"; exit 1; }
mkdir -p /home/tester /run/user/0 && chmod 700 /run/user/0 && cd /home/tester
export XDG_RUNTIME_DIR=/run/user/0
tar -xaf /tmp/bundle || { echo "=== [fail] extract"; exit 1; }
B=/home/tester/ubuntu-tweak-bundle

echo "=== [smoke] dependency imports"
"$B/bin/ubuntu-tweak-shell" - <<'PY' || { echo "=== [fail] imports"; exit 1; }
from __future__ import print_function
import importlib, sys
mods = ["dbus", "dbus.service", "dbus.mainloop.glib", "apt", "apt_pkg", "aptsources.sourceslist",
        "xdg.DesktopEntry", "lxml.etree", "cairo", "aptdaemon.client", "aptdaemon.gtk3widgets",
        "defer", "gi"]
bad = []
for m in mods:
    try:
        importlib.import_module(m); print("ok  ", m)
    except Exception as e:
        bad.append(m); print("FAIL", m, "->", e)
sys.exit(1 if bad else 0)
PY

echo "=== [smoke] launching GUI for ${SECONDS_ALIVE}s under Xvfb"
log=/tmp/ut.log
HOME=/home/tester timeout "$SECONDS_ALIVE" dbus-run-session -- xvfb-run -a -s "-screen 0 1280x1024x24" "$B/bin/ubuntu-tweak" >"$log" 2>&1
rc=$?
cat "$log"
if grep -q "Traceback" "$log"; then echo "=== [fail] traceback during launch"; exit 1; fi
if [ "$rc" -ne 124 ]; then echo "=== [fail] app exited early with rc=$rc"; exit 1; fi
echo "=== [smoke] OK: app ran ${SECONDS_ALIVE}s with no traceback"
INNER
