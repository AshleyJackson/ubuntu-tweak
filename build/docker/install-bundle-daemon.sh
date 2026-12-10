#!/usr/bin/env bash
set -euo pipefail

ACTION=${1:-install}
case "$ACTION" in
  install|remove) ;;
  *) echo "usage: $0 [install|remove]" >&2; exit 2 ;;
esac

BUNDLE_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
INSTALL_DIR=/opt/ubuntu-tweak-bundle
TEST_ROOT=${UT_INSTALL_TEST_ROOT:-}

if [[ -n "$TEST_ROOT" ]]; then
  mkdir -p "$TEST_ROOT"
  TEST_ROOT="$(cd "$TEST_ROOT" && pwd)"
  INSTALL_OWNER=()
  system_path() { printf '%s%s' "$TEST_ROOT" "$1"; }
elif [[ ${EUID:-$(id -u)} -eq 0 ]]; then
  INSTALL_OWNER=(-o root -g root)
  system_path() { printf '%s' "$1"; }
else
  echo "Daemon integration changes system files. Run the bundle as root with install-daemon." >&2
  exit 1
fi

DBUS_CONFIG_SOURCE="$BUNDLE_ROOT/app/data/ubuntu-tweak-daemon.conf"
DBUS_SERVICE_SOURCE="$BUNDLE_ROOT/app/data/com.ubuntu_tweak.daemon.service"
POLKIT_SOURCE="$BUNDLE_ROOT/usr/share/polkit-1/actions/com.ubuntu-tweak.daemon.policy"
for source in "$DBUS_CONFIG_SOURCE" "$DBUS_SERVICE_SOURCE" "$POLKIT_SOURCE" \
              "$BUNDLE_ROOT/bin/ubuntu-tweak-daemon"; do
  if [[ ! -f "$source" ]]; then
    echo "Required daemon integration file is missing: $source" >&2
    exit 1
  fi
done

DBUS_CONFIG_DEST=$(system_path /etc/dbus-1/system.d/ubuntu-tweak-daemon.conf)
DBUS_SERVICE_DEST=$(system_path /usr/share/dbus-1/system-services/com.ubuntu_tweak.daemon.service)
POLKIT_DEST=$(system_path /usr/share/polkit-1/actions/com.ubuntu-tweak.daemon.policy)
INSTALL_DEST=$(system_path "$INSTALL_DIR")
MARKER="$INSTALL_DEST/.ubuntu-tweak-daemon-integration"

SERVICE_TMP=$(mktemp)
STAGE=
cleanup() {
  rm -f -- "$SERVICE_TMP"
  if [[ -n "$STAGE" && -d "$STAGE" ]]; then
    rm -rf -- "$STAGE"
  fi
}
trap cleanup EXIT

sed "s|^Exec=.*$|Exec=$INSTALL_DIR/bin/ubuntu-tweak-daemon|" \
  "$DBUS_SERVICE_SOURCE" > "$SERVICE_TMP"
if ! grep -q '^Exec=' "$SERVICE_TMP"; then
  echo "The D-Bus service template has no Exec entry." >&2
  exit 1
fi

check_destination() {
  local destination=$1 source=$2
  if [[ -L "$destination" ]]; then
    echo "Refusing to use a symlink for a system service file: $destination" >&2
    return 1
  fi
  if [[ -e "$destination" ]]; then
    if ! cmp -s "$source" "$destination"; then
      echo "Refusing to overwrite unrelated system file: $destination" >&2
      return 1
    fi
    if [[ -z "$TEST_ROOT" ]]; then
      local owner mode
      owner=$(stat -c '%u' "$destination")
      mode=$(stat -c '%a' "$destination")
      if [[ "$owner" != 0 ]] || (( (8#$mode & 0022) != 0 )); then
        echo "Refusing insecure ownership or permissions on: $destination" >&2
        return 1
      fi
    fi
  fi
}

check_managed_install() {
  if [[ -L "$INSTALL_DEST" || ! -d "$INSTALL_DEST" || ! -f "$MARKER" || -L "$MARKER" ]]; then
    echo "Refusing to use an unmanaged installation directory: $INSTALL_DEST" >&2
    return 1
  fi
  if [[ -z "$TEST_ROOT" ]]; then
    local owner mode
    owner=$(stat -c '%u' "$INSTALL_DEST")
    mode=$(stat -c '%a' "$INSTALL_DEST")
    if [[ "$owner" != 0 ]] || (( (8#$mode & 0022) != 0 )); then
      echo "Refusing insecure ownership or permissions on: $INSTALL_DEST" >&2
      return 1
    fi
  fi
}

check_system_parent() {
  local parent
  parent=$(dirname "$1")
  [[ -n "$TEST_ROOT" ]] && return 0
  while [[ "$parent" != / ]]; do
    if [[ -e "$parent" || -L "$parent" ]]; then
      if [[ -L "$parent" || ! -d "$parent" ]]; then
        echo "Refusing unsafe system directory: $parent" >&2
        return 1
      fi
      local owner mode
      owner=$(stat -c '%u' "$parent")
      mode=$(stat -c '%a' "$parent")
      if [[ "$owner" != 0 ]] || (( (8#$mode & 0022) != 0 )); then
        echo "Refusing insecure system directory: $parent" >&2
        return 1
      fi
    fi
    parent=$(dirname "$parent")
  done
}

install_file() {
  local source=$1 destination=$2
  if [[ ! -e "$destination" && ! -L "$destination" ]]; then
    install -D -m 0644 "${INSTALL_OWNER[@]}" "$source" "$destination"
  fi
}

reload_system_bus() {
  if [[ -n "$TEST_ROOT" ]]; then
    return
  fi
  if command -v dbus-send >/dev/null 2>&1 &&
     dbus-send --system --type=method_call \
       --dest=org.freedesktop.DBus /org/freedesktop/DBus \
       org.freedesktop.DBus.ReloadConfig >/dev/null 2>&1; then
    echo "Reloaded the system D-Bus configuration."
  else
    echo "System D-Bus could not be reloaded. Restart D-Bus or reboot to load the new service." >&2
  fi
}

check_system_parent "$DBUS_CONFIG_DEST"
check_system_parent "$DBUS_SERVICE_DEST"
check_system_parent "$POLKIT_DEST"
check_system_parent "$INSTALL_DEST"

if [[ "$ACTION" == install ]]; then
  check_destination "$DBUS_CONFIG_DEST" "$DBUS_CONFIG_SOURCE"
  check_destination "$DBUS_SERVICE_DEST" "$SERVICE_TMP"
  check_destination "$POLKIT_DEST" "$POLKIT_SOURCE"
  if [[ -e "$INSTALL_DEST" || -L "$INSTALL_DEST" ]]; then
    check_managed_install
  fi

  if [[ ! -f "$MARKER" ]]; then
    install -d -m 0755 "$(dirname "$INSTALL_DEST")"
    STAGE=$(mktemp -d "$(dirname "$INSTALL_DEST")/.ubuntu-tweak-bundle.XXXXXX")
    cp -a "$BUNDLE_ROOT/." "$STAGE/"
    printf '%s\n' "Installed by the Ubuntu Tweak single-file bundle." > "$STAGE/.ubuntu-tweak-daemon-integration"
    if [[ -z "$TEST_ROOT" ]]; then
      chown -R root:root "$STAGE"
    fi
    chmod -R a+rX,go-w,a-s,a-t "$STAGE"
    mv -- "$STAGE" "$INSTALL_DEST"
    STAGE=
  fi

  install_file "$DBUS_CONFIG_SOURCE" "$DBUS_CONFIG_DEST"
  install_file "$SERVICE_TMP" "$DBUS_SERVICE_DEST"
  install_file "$POLKIT_SOURCE" "$POLKIT_DEST"
  reload_system_bus
  echo "Installed the root-owned daemon at $INSTALL_DIR."
  echo "Restart Ubuntu Tweak to enable advanced features."
else
  if [[ ! -e "$INSTALL_DEST" && ! -L "$INSTALL_DEST" ]]; then
    echo "No Ubuntu Tweak daemon integration installed at $INSTALL_DIR." >&2
    exit 1
  fi
  check_managed_install

  # Removal must validate against the resources owned by the installed bundle,
  # which can be older than the bundle used to request removal.
  DBUS_CONFIG_SOURCE="$INSTALL_DEST/app/data/ubuntu-tweak-daemon.conf"
  DBUS_SERVICE_SOURCE="$INSTALL_DEST/app/data/com.ubuntu_tweak.daemon.service"
  POLKIT_SOURCE="$INSTALL_DEST/usr/share/polkit-1/actions/com.ubuntu-tweak.daemon.policy"
  for source in "$DBUS_CONFIG_SOURCE" "$DBUS_SERVICE_SOURCE" "$POLKIT_SOURCE"; do
    if [[ ! -f "$source" || -L "$source" ]]; then
      echo "Installed daemon resource is missing or unsafe: $source" >&2
      exit 1
    fi
  done
  sed "s|^Exec=.*$|Exec=$INSTALL_DIR/bin/ubuntu-tweak-daemon|" \
    "$DBUS_SERVICE_SOURCE" > "$SERVICE_TMP"

  check_destination "$DBUS_CONFIG_DEST" "$DBUS_CONFIG_SOURCE"
  check_destination "$DBUS_SERVICE_DEST" "$SERVICE_TMP"
  check_destination "$POLKIT_DEST" "$POLKIT_SOURCE"

  rm -f -- "$DBUS_CONFIG_DEST" "$DBUS_SERVICE_DEST" "$POLKIT_DEST"
  rm -rf -- "$INSTALL_DEST"
  reload_system_bus
  echo "Removed the Ubuntu Tweak daemon integration."
fi
