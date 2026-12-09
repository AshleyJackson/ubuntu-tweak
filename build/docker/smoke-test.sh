#!/usr/bin/env bash
# Run a bundle tarball or self-extracting .run on a clean, modern distro the
# way an end user would: extract, import dependencies, then launch the GUI under
# Xvfb and fail on any traceback or early exit.
set -uo pipefail
ARTIFACT=${1:?usage: smoke-test.sh <bundle.tar.gz|tar.xz|binary.run> [host-image]}
HOST_IMAGE=${2:-ubuntu:24.04}
SECONDS_ALIVE=${SMOKE_SECONDS:-20}

docker run --rm -i -v "$(readlink -f "$ARTIFACT"):/tmp/artifact:ro" \
  -e ARTIFACT_NAME="$(basename "$ARTIFACT")" \
  -e SECONDS_ALIVE="$SECONDS_ALIVE" "$HOST_IMAGE" bash -s <<'INNER'
set -uo pipefail
echo "=== [smoke] host: $(. /etc/os-release; echo "$PRETTY_NAME")"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null && apt-get install -y -qq --no-install-recommends xvfb xauth x11-utils dbus dbus-x11 xz-utils lsb-release \
  libgl1 libegl1 libx11-6 libx11-xcb1 libxcb1 libfontconfig1 libfreetype6 fonts-dejavu-core >/dev/null || { echo "=== [fail] could not install test deps"; exit 1; }
if ! id tester >/dev/null 2>&1; then
  useradd --create-home --shell /bin/bash tester
fi
mkdir -p /home/tester "/run/user/$(id -u tester)"
chown -R tester:tester /home/tester "/run/user/$(id -u tester)"
chmod 700 "/run/user/$(id -u tester)"
export XDG_RUNTIME_DIR="/run/user/$(id -u tester)"
cd /home/tester
if [[ "$ARTIFACT_NAME" == *.run ]]; then
  /tmp/artifact --noexec --target /home/tester/ubuntu-tweak-bundle \
    || { echo "=== [fail] self-extracting archive extraction"; exit 1; }
  APP=/tmp/artifact
else
  tar -xaf /tmp/artifact || { echo "=== [fail] extract"; exit 1; }
  chmod -R a+rX,go-w,a-s,a-t /home/tester/ubuntu-tweak-bundle
  APP=/home/tester/ubuntu-tweak-bundle/bin/ubuntu-tweak
fi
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

echo "=== [smoke] test staged daemon install, repeat install, and removal"
STAGE_ROOT=$(mktemp -d /tmp/ut-system-stage.XXXXXX)
UT_INSTALL_TEST_ROOT="$STAGE_ROOT" "$B/bin/ubuntu-tweak" install-daemon \
  || { echo "=== [fail] staged daemon install"; exit 1; }
UT_INSTALL_TEST_ROOT="$STAGE_ROOT" "$B/bin/ubuntu-tweak" install-daemon \
  || { echo "=== [fail] repeated daemon install"; exit 1; }
grep -q '^Exec=/opt/ubuntu-tweak-bundle/bin/ubuntu-tweak-daemon$' \
  "$STAGE_ROOT/usr/share/dbus-1/system-services/com.ubuntu_tweak.daemon.service" \
  || { echo "=== [fail] staged D-Bus service path"; exit 1; }
UT_INSTALL_TEST_ROOT="$STAGE_ROOT" "$B/bin/ubuntu-tweak" remove-daemon \
  || { echo "=== [fail] staged daemon removal"; exit 1; }
if [ -e "$STAGE_ROOT/opt/ubuntu-tweak-bundle" ] ||
   [ -e "$STAGE_ROOT/etc/dbus-1/system.d/ubuntu-tweak-daemon.conf" ] ||
   [ -e "$STAGE_ROOT/usr/share/dbus-1/system-services/com.ubuntu_tweak.daemon.service" ] ||
   [ -e "$STAGE_ROOT/usr/share/polkit-1/actions/com.ubuntu-tweak.daemon.policy" ]; then
  echo "=== [fail] staged daemon removal left installed files"; exit 1
fi
rm -rf -- "$STAGE_ROOT"

echo "=== [smoke] install and activate bundled root daemon"
mkdir -p /run/dbus
if [ ! -s /etc/machine-id ]; then
  dbus-uuidgen > /etc/machine-id || { echo "=== [fail] generate system machine ID"; exit 1; }
fi
dbus-uuidgen --ensure=/etc/machine-id || { echo "=== [fail] validate system machine ID"; exit 1; }
if [ ! -S /run/dbus/system_bus_socket ]; then
  dbus-daemon --system --fork --nopidfile || { echo "=== [fail] start system D-Bus"; exit 1; }
fi
"$B/bin/ubuntu-tweak" install-daemon || { echo "=== [fail] install daemon integration"; exit 1; }
if ! dbus-send --system --print-reply --dest=com.ubuntu_tweak.daemon \
  /com/ubuntu_tweak/daemon org.freedesktop.DBus.Introspectable.Introspect >/dev/null; then
  echo "=== [diagnostic] starting installed daemon directly"
  daemon_log=/tmp/ut-daemon.log
  timeout 10 "$B/bin/ubuntu-tweak-daemon" --debug >"$daemon_log" 2>&1
  daemon_rc=$?
  cat "$daemon_log"
  echo "=== [diagnostic] direct daemon exit code: $daemon_rc"
  echo "=== [fail] system D-Bus did not activate the bundled daemon"
  exit 1
fi

echo "=== [smoke] resolve missing icons under Xvfb"
icon_log=/tmp/ut-icon-fallback.log
runuser -u tester -- env HOME=/home/tester \
  XDG_RUNTIME_DIR="/run/user/$(id -u tester)" \
  xvfb-run -a "$B/bin/ubuntu-tweak-shell" - >"$icon_log" 2>&1 <<'PY' \
  || { cat "$icon_log"; echo "=== [fail] icon fallback checks"; exit 1; }
from __future__ import print_function
import os
import logging
from gi.repository import Gtk
Gtk.init([])

from ubuntutweak.utils import icon
from ubuntutweak.common.consts import DATA_DIR
icon_errors = []
class IconErrorCapture(logging.Handler):
    def emit(self, record):
        if record.levelno >= logging.ERROR:
            icon_errors.append(record.getMessage())
handler = IconErrorCapture()
icon_logger = logging.getLogger("utils.icon")
icon_logger.addHandler(handler)
names = ["gtk-execute", "auth-sim-missing-symbolic",
         "network-cellular-signal-ok-secure-symbolic", "sysprof-disk",
         "ubuntu-tweak", "ubuntu-tweak-smoke-test-missing-icon"]
for name in names:
    pixbuf = icon.get_from_name(name, size=24)
    if pixbuf is None or pixbuf.get_width() != 24 or pixbuf.get_height() != 24:
        raise SystemExit("No 24px fallback pixbuf for %s" % name)
if icon.get_from_name('ubuntu-tweak', size=24, only_path=True) is None:
    raise SystemExit("No icon path for the bundled application icon")
list_pixbuf = icon.get_from_list(
    ["ubuntu-tweak-smoke-test-missing-icon"], size=24)
if list_pixbuf is None or list_pixbuf.get_width() != 24:
    raise SystemExit("No fallback for a missing icon list")
wallpaper_icon = icon.get_from_file(
    os.path.join(DATA_DIR, 'pixmaps', 'love-wallpaper.png'), size=24)
if wallpaper_icon is None or wallpaper_icon.get_width() != 24:
    raise SystemExit("No fallback for the wallpaper module icon")
icon_logger.removeHandler(handler)
if icon_errors:
    raise SystemExit("Unexpected icon error logs: %s" % icon_errors)
print("icon fallback checks: %d passed without error logs" % len(names))
PY
cat "$icon_log"
if grep -E "Could not find the icon '(gtk-execute|auth-sim-missing-symbolic|auth-sim-missing|network-cellular|network-cellular-signal-ok-secure-symbolic|network-cellular-signal-excellent-symbolic|sysprof-disk|system-run|application-x-executable|drive-harddisk|image-missing|ubuntu-tweak)'" "$icon_log"; then
  echo "=== [fail] a reported icon still produced a GTK warning"; exit 1
fi

echo "=== [smoke] verify fixed 800x600 window size"
geometry_log=/tmp/ut-size.log
runuser -u tester -- env HOME=/home/tester \
  XDG_RUNTIME_DIR="/run/user/$(id -u tester)" \
  timeout 20 dbus-run-session -- xvfb-run -a \
  -s "-screen 0 1280x1024x24" bash -c '
    set -uo pipefail
    timeout 8 "$1" >"$2" 2>&1 &
    app_pid=$!
    window_tree=
    for attempt in $(seq 1 30); do
      window_tree=$(xwininfo -root -tree 2>/dev/null)
      printf "%s\n" "$window_tree" | grep -F "\"Ubuntu Tweak\"" >/dev/null && break
      sleep 0.2
    done
    geometry_ok=0
    if printf "%s\n" "$window_tree" | grep -F "\"Ubuntu Tweak\"" | grep -F "800x600+" >/dev/null; then
      geometry_ok=1
    fi
    wait "$app_pid"
    app_rc=$?
    if [ "$geometry_ok" -eq 1 ]; then
      echo "Window geometry: 800x600"
    else
      echo "Window geometry was not 800x600" >&2
    fi
    if [ "$geometry_ok" -ne 1 ] || [ "$app_rc" -ne 124 ]; then
      printf "%s\n" "$window_tree"
      cat "$2"
      exit 1
    fi
  ' _ "$APP" "$geometry_log" \
  || { echo "=== [fail] window is not fixed at 800x600"; exit 1; }

echo "=== [smoke] launching GUI for ${SECONDS_ALIVE}s under Xvfb"
log=/tmp/ut.log
runuser -u tester -- env HOME=/home/tester \
  XDG_RUNTIME_DIR="/run/user/$(id -u tester)" \
  timeout "$SECONDS_ALIVE" dbus-run-session -- xvfb-run -a \
  -s "-screen 0 1280x1024x24" "$APP" >"$log" 2>&1
rc=$?
cat "$log"
if grep -q "Traceback" "$log"; then echo "=== [fail] traceback during launch"; exit 1; fi
if grep -Fq "NoneType' object has no attribute 'get_dbus_method" "$log"; then
  echo "=== [fail] bundled D-Bus daemon was unavailable"; exit 1
fi
if [ "$rc" -ne 124 ]; then echo "=== [fail] app exited early with rc=$rc"; exit 1; fi
echo "=== [smoke] OK: app ran ${SECONDS_ALIVE}s with no traceback"
INNER
