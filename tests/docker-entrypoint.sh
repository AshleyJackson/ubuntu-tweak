#!/usr/bin/env bash
set -euo pipefail

cd /src

export HOME=/tmp/ubuntu-tweak-test-home
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_CACHE_HOME="$HOME/.cache"
export GSETTINGS_SCHEMA_DIR=/usr/share/glib-2.0/schemas
export GSETTINGS_BACKEND=memory
export GCONF_CONFIG_SOURCE="xml:readwrite:$HOME/.gconf"
export UT_DOCKER_TESTS=1
export UT_PACKAGING_PYTHON=/usr/bin/python3.9
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" /run/dbus
chmod 0700 "$HOME"

# Merge the application's and test-only schemas with the container's schemas.
SCHEMA_DIR=/usr/share/glib-2.0/schemas
cp data/com.ubuntu-tweak.tweak.gschema.xml "$SCHEMA_DIR/"
cp tests/fixtures/gsettings/com.canonical.indicator.session.gschema.xml "$SCHEMA_DIR/"
cp tests/fixtures/gsettings/ubuntu-tweak-test.gschema.override "$SCHEMA_DIR/"
glib-compile-schemas --strict "$SCHEMA_DIR"

# The legacy tests use these GConf defaults to verify schema override parsing.
mkdir -p /usr/share/gconf/defaults
cp tests/fixtures/gconf-defaults/ubuntu-tweak-tests \
  /usr/share/gconf/defaults/ubuntu-tweak-tests

dbus-uuidgen --ensure=/etc/machine-id
if [[ ! -S /run/dbus/system_bus_socket ]]; then
  dbus-daemon --system --fork --nopidfile
fi

echo "=== [tests] compile all Python 3 source"
"$PYENV_ROOT/versions/3.9.25/bin/python" -m compileall -q -f \
  ubuntu-tweak ubuntutweak tests data/script-worker data/uturl \
  data/ubuntu-tweak-daemon data/unity-lens-tweak

echo "=== [tests] Python 3.9 unit suite under Xvfb"
xvfb-run -a -s "-screen 0 1280x1024x24" bash -c '
  eval "$(dbus-launch --sh-syntax --exit-with-session)"
  exec timeout --signal=TERM --kill-after=5s "${UT_TEST_TIMEOUT:-180}" \
    "$PYENV_ROOT/versions/3.9.25/bin/python" -m unittest discover -s tests \
    -p "${UT_TEST_PATTERN:-test_*.py}"
'

echo "=== [tests] Python 3.9 unit suite passed"
