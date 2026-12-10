#!/usr/bin/env bash
set -euo pipefail

# Run inside the Python 3.9 builder container. Builds a self-contained-ish bundle tarball.
# "Self-contained" here means: pyenv Python 3.9 + app code + data + Python deps + launchers
# bundled together; system GI/GTK/dbus libs are also copied in for portability on linux x86_64.

OUT=${1:-/out}
BUNDLE_NAME=${BUNDLE_NAME:-ubuntu-tweak-bundle}
BINARY_NAME=${BINARY_NAME:-ubuntu-tweak}
BUNDLE="$OUT/$BUNDLE_NAME"
ROOT=/opt/bundle-root
PYENV_ROOT=/opt/pyenv
PYVER=3.9.25

rm -rf "$BUNDLE"
mkdir -p "$BUNDLE"/{bin,lib,libexec,share,python,env}

echo ">>> copying pyenv python"
mkdir -p "$BUNDLE/pyenv"
cp -a "$PYENV_ROOT/versions/$PYVER" "$BUNDLE/pyenv/$PYVER"

echo ">>> copying app install prefix"
# setup.py installed into /opt/bundle-root/usr
if [ -d "$ROOT/usr" ]; then
  cp -a "$ROOT/usr/." "$BUNDLE/usr/" 2>/dev/null || true
fi
mkdir -p "$BUNDLE/usr/share" "$BUNDLE/usr/bin"
POLICY_CACHE=$(mktemp /tmp/ut-policy-cache.XXXXXX)
POLICY_FILE=$(mktemp /tmp/ut-policy.XXXXXX)
intltool-merge --quiet --xml-style --cache="$POLICY_CACHE" \
  /src/po /src/data/com.ubuntu-tweak.daemon.policy.in "$POLICY_FILE"
grep -q 'com.ubuntu-tweak.daemon.packages' "$POLICY_FILE"
install -D -m 0644 "$POLICY_FILE" \
  "$BUNDLE/usr/share/polkit-1/actions/com.ubuntu-tweak.daemon.policy"
rm -f "$POLICY_CACHE" "$POLICY_FILE"

# Also copy source package + data directly for robustness (setup.py on 0.8.x is quirky)
mkdir -p "$BUNDLE/app"
cp -a /src/ubuntutweak "$BUNDLE/app/"
cp -a /src/data "$BUNDLE/app/"
cp -a /src/ubuntu-tweak "$BUNDLE/app/ubuntu-tweak"
cp -a /src/setup.py /src/setup.cfg /src/README /src/COPYING "$BUNDLE/app/" 2>/dev/null || true

echo ">>> copying WebKitGTK helper processes"
WEBKIT_HELPER_SRC=/usr/lib/x86_64-linux-gnu/webkit2gtk-4.0
WEBKIT_HELPER_DIR="$BUNDLE/app/webkit2gtk-4.0"
for helper in WebKitNetworkProcess WebKitWebProcess; do
  if [ ! -x "$WEBKIT_HELPER_SRC/$helper" ]; then
    echo "!!! missing required WebKit helper: $WEBKIT_HELPER_SRC/$helper"
    exit 1
  fi
done
mkdir -p "$WEBKIT_HELPER_DIR"
cp -a "$WEBKIT_HELPER_SRC/." "$WEBKIT_HELPER_DIR/"
mkdir -p "$WEBKIT_HELPER_DIR/real"
for helper_path in "$WEBKIT_HELPER_DIR"/WebKit*Process; do
  [ -f "$helper_path" ] || continue
  helper_name=$(basename "$helper_path")
  mv "$helper_path" "$WEBKIT_HELPER_DIR/real/$helper_name"
  cat > "$helper_path" <<WRAPPER
#!/bin/sh
set -eu
HERE="\$(CDPATH= cd -- "\$(dirname -- "\$0")" && pwd)"
export LD_LIBRARY_PATH="\$HERE/../../lib64\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}"
exec "\$HERE/real/$helper_name" "\$@"
WRAPPER
  chmod 0755 "$helper_path"
done

echo ">>> copying system python packages"
# Copy Python 3 packages and their top-level extension modules. They are built
# for the matching CPython 3.9 ABI in the pinned Debian Bullseye builder.
SYS_DIST=/usr/lib/python3/dist-packages
mkdir -p "$BUNDLE/sys-python"
for p in "$SYS_DIST"/*; do
  case "$(basename "$p")" in
    setuptools|setuptools-*|setuptools.pth|pkg_resources*|easy_install*|_markerlib|DistUtilsExtra|python_distutils_extra-*|README) continue ;;
  esac
  cp -rL "$p" "$BUNDLE/sys-python/"
done
for m in dbus _dbus_bindings _dbus_glib_bindings apt apt_pkg apt_inst aptsources defer gi cairo lxml xdg ccm compizconfig; do
  if ! compgen -G "$BUNDLE/sys-python/$m*" >/dev/null; then echo "!!! missing python module $m"; exit 1; fi
done

echo ">>> copying typelibs and gsettings schemas"
mkdir -p "$BUNDLE/usr/lib/girepository-1.0" "$BUNDLE/usr/share/glib-2.0/schemas"
mkdir -p "$BUNDLE/usr/share/locale"
cp -a /usr/lib/girepository-1.0/*.typelib "$BUNDLE/usr/lib/girepository-1.0/" 2>/dev/null || true
cp -a /usr/lib/x86_64-linux-gnu/girepository-1.0/*.typelib "$BUNDLE/usr/lib/girepository-1.0/" 2>/dev/null || true
# Keep desktop schemas on the host: the builder's old copies otherwise mask
# newer system keys when GLib searches the bundle before system schema sources.
install -m 0644 /src/data/com.ubuntu-tweak.tweak.gschema.xml \
  "$BUNDLE/usr/share/glib-2.0/schemas/com.ubuntu-tweak.tweak.gschema.xml"
for po in /src/po/*.po; do
  language=$(basename "$po" .po)
  test -f "$BUNDLE/usr/share/locale/$language/LC_MESSAGES/ubuntu-tweak.mo"
done
glib-compile-schemas "$BUNDLE/usr/share/glib-2.0/schemas"

echo ">>> copying GTK/GIO plugins"
# The host's pixbuf loaders, GIO modules and GTK input methods can mismatch the
# bundled GTK stack; ship the builder's copies.
ARCHLIB=/usr/lib/x86_64-linux-gnu
mkdir -p "$BUNDLE/usr/lib/gdk-pixbuf-2.0/loaders" "$BUNDLE/usr/lib/gio/modules" "$BUNDLE/libexec"
cp -a "$ARCHLIB"/gdk-pixbuf-2.0/2.10.0/loaders/*.so "$BUNDLE/usr/lib/gdk-pixbuf-2.0/loaders/"
cp -a "$ARCHLIB"/gdk-pixbuf-2.0/gdk-pixbuf-query-loaders "$BUNDLE/libexec/"
for m in libdconfsettings.so libgiognutls.so; do cp -a "$ARCHLIB/gio/modules/$m" "$BUNDLE/usr/lib/gio/modules/"; done
gio-querymodules "$BUNDLE/usr/lib/gio/modules" 2>/dev/null || /usr/lib/x86_64-linux-gnu/glib-2.0/gio-querymodules "$BUNDLE/usr/lib/gio/modules"

echo ">>> collecting shared library closure"
# Bundle every library any bundled ELF needs (ldd output is already transitive),
# except ones that must match the host: glibc, the GL/DRM driver stack, the X
# core libX11/libxcb (must match each other), fontconfig/freetype (host config formats) and the C++ runtime
# (host GL drivers need the host's newer libstdc++).
mkdir -p "$BUNDLE/lib64"
host_lib() {
  case "$1" in
    linux-vdso.so*|ld-linux*|libc.so.*|libpthread.so.*|libm.so.*|libdl.so.*|librt.so.*|libresolv.so.*|libutil.so.*|libnsl.so.*|libcrypt.so.*|libanl.so.*|libnss_*) return 0 ;;
    # Host Mesa loads the host Wayland ABI; newer Mesa needs symbols absent in
    # the builder's old libwayland-client.
    libwayland-*.so*) return 0 ;;
    libGL.so*|libGLX*|libGLdispatch*|libEGL*|libgbm*|libdrm*|libglapi*|libxshmfence*) return 0 ;;
    libX11.so*|libX11-xcb.so*|libxcb.so.*) return 0 ;;
    libfontconfig*|libfreetype*|libstdc++*|libgcc_s*|libz.so*) return 0 ;;
  esac
  return 1
}
declare -A seen=()
missing=0
while IFS= read -r -d '' elf; do
  [[ $(file -b "$elf") == ELF* ]] || continue
  while IFS= read -r line; do
    if [[ $line == *"=> not found"* ]]; then echo "!!! $elf: $line"; missing=1; continue; fi
    lib=$(awk '/=> \//{print $3} /^\//{print $1}' <<<"$line")
    [ -n "$lib" ] && [ -f "$lib" ] || continue
    base=$(basename "$lib")
    host_lib "$base" && continue
    [ -n "${seen[$base]:-}" ] && continue
    seen[$base]=1
    cp -L "$lib" "$BUNDLE/lib64/$base"
  done < <(LD_LIBRARY_PATH="$BUNDLE/lib64" ldd "$elf" 2>/dev/null || true)
done < <(find "$BUNDLE/pyenv" "$BUNDLE/sys-python" "$BUNDLE/usr/lib" \
          "$BUNDLE/libexec" "$WEBKIT_HELPER_DIR" -type f \
          \( -name '*.so' -o -name '*.so.*' -o -perm -u+x \) -print0)
if compgen -G "$BUNDLE/lib64/libwayland-*.so*" >/dev/null; then
  echo "!!! host Wayland libraries must not be bundled with the Mesa EGL stack"
  exit 1
fi
# GI dlopens each typelib's shared-library by soname, so ldd never sees them;
# the names are stored in the typelib itself (comma-separated when several).
gi_libs=$(for t in "$BUNDLE"/usr/lib/girepository-1.0/*.typelib; do strings -a "$t"; done \
          | tr ',' '\n' | grep -E '^lib[^/ ]+\.so(\.[0-9]+)*$' | sort -u)
echo "typelib libraries: $(echo $gi_libs)"
for lib in $gi_libs; do
  host_lib "$lib" && continue
  if [ -z "${seen[$lib]:-}" ]; then
    # No early exit in awk: under pipefail a SIGPIPE'd ldconfig fails the script.
    src=$(/sbin/ldconfig -p | awk -v l="$lib" '$1==l && /x86-64/ && !s {s=$NF} END {print s}')
    [ -n "$src" ] || { echo "!!! cannot find $lib"; exit 1; }
    cp -L "$src" "$BUNDLE/lib64/$lib"; seen[$lib]=1
    while IFS= read -r dep; do
      b=$(basename "$dep"); host_lib "$b" && continue; [ -n "${seen[$b]:-}" ] && continue
      seen[$b]=1; cp -L "$dep" "$BUNDLE/lib64/$b"
    done < <(ldd "$src" | awk '/=> \//{print $3}')
  fi
done
[ "$missing" = 0 ] || { echo "!!! unresolved libraries above"; exit 1; }

echo ">>> relocating WebKitGTK helper process path"
WEBKIT_LIBRARY=$(find "$BUNDLE/lib64" -maxdepth 1 -type f \
  -name 'libwebkit2gtk-4.0.so.37*' -print -quit)
[ -n "$WEBKIT_LIBRARY" ] || {
  echo "!!! bundled libwebkit2gtk-4.0.so.37 not found"
  exit 1
}
"$PYENV_ROOT/versions/$PYVER/bin/python" - \
  "$WEBKIT_LIBRARY" \
  "/usr/lib/x86_64-linux-gnu/webkit2gtk-4.0" \
  "././webkit2gtk-4.0" <<'PY'
import os
import sys

library, old_path, new_path = sys.argv[1:]
old = old_path.encode('ascii')
new = new_path.encode('ascii')
if len(new) > len(old):
    raise SystemExit('relocated WebKit path is longer than the compiled path')

with open(library, 'rb') as stream:
    original = stream.read()
needle = old + b'\0'
count = original.count(needle)
if count < 1:
    raise SystemExit('compiled WebKit helper path was not found in ' + library)

replacement = new + (b'\0' * (len(old) - len(new) + 1))
patched = original.replace(needle, replacement)
if len(patched) != len(original) or patched.count(replacement) != count:
    raise SystemExit('WebKit helper path patch failed its length/count checks')
if patched[:4] != b'\x7fELF':
    raise SystemExit('WebKit library is not an ELF binary')

with open(library, 'wb') as stream:
    stream.write(patched)

print('Patched %d helper path(s) in %s' % (count, library))
PY
echo "bundled ${#seen[@]} libraries; $(du -sh "$BUNDLE/lib64" | cut -f1)"

echo ">>> writing launchers"
cat > "$BUNDLE/libexec/env.sh" <<'ENVSH'
# Sourced by bin/* with HERE set to the bundle root. The bundled libraries must
# not be forced on host programs the app runs (dpkg-query, pkexec, ...):
# sys-python/sitecustomize.py restores the UT_ORIG_* values once Python has
# started. Only variables consumed at process startup are listed; GLib reads
# GI_TYPELIB_PATH, GIO_MODULE_DIR etc. lazily, so those must stay set.
if [ -z "${UT_BUNDLE_ROOT:-}" ]; then
  for _v in LD_LIBRARY_PATH PYTHONPATH PYTHONNOUSERSITE PYENV_ROOT; do
    if [ -n "${!_v+x}" ]; then export "UT_ORIG_$_v=${!_v}"; else export "UT_ORIG_$_v=__UNSET__"; fi
  done
  unset _v
fi
export UT_BUNDLE_ROOT="$HERE"

# loaders.cache must hold absolute paths, so build it for wherever the bundle lives.
_ut_cache="${XDG_CACHE_HOME:-$HOME/.cache}/ubuntu-tweak-bundle"
mkdir -p "$_ut_cache"
export GDK_PIXBUF_MODULE_FILE="$_ut_cache/loaders.cache"
LD_LIBRARY_PATH="$HERE/lib64" GDK_PIXBUF_MODULEDIR="$HERE/usr/lib/gdk-pixbuf-2.0/loaders" \
  "$HERE/libexec/gdk-pixbuf-query-loaders" > "$GDK_PIXBUF_MODULE_FILE.tmp" 2>/dev/null \
  && mv -f "$GDK_PIXBUF_MODULE_FILE.tmp" "$GDK_PIXBUF_MODULE_FILE"
unset _ut_cache

export PYENV_ROOT="$HERE/pyenv"
export PATH="$HERE/pyenv/3.9.25/bin:$PATH"
export GI_TYPELIB_PATH="$HERE/usr/lib/girepository-1.0"
export XDG_DATA_DIRS="$HERE/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
export GSETTINGS_SCHEMA_DIR="$HERE/usr/share/glib-2.0/schemas"
export UBUNTU_TWEAK_LOCALE_DIR="$HERE/usr/share/locale"
export GIO_MODULE_DIR="$HERE/usr/lib/gio/modules"
export WEBKIT_INJECTED_BUNDLE_PATH="$HERE/app/webkit2gtk-4.0/injected-bundle/"
unset GIO_EXTRA_MODULES GTK_PATH GTK_MODULES GTK3_MODULES GTK_IM_MODULE_FILE
export GTK_IM_MODULE=gtk-im-context-simple
export NO_AT_BRIDGE=1
export PYTHONPATH="$HERE/sys-python:$HERE/app${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONNOUSERSITE=1
# Set last so only the exec'd Python inherits it, not the commands above.
_ut_host_ld="${UT_ORIG_LD_LIBRARY_PATH#__UNSET__}"
export LD_LIBRARY_PATH="$HERE/lib64${_ut_host_ld:+:$_ut_host_ld}"
unset _ut_host_ld
ENVSH

cat > "$BUNDLE/sys-python/sitecustomize.py" <<'PY'
# Bundle launcher support: glibc read LD_LIBRARY_PATH when this process started,
# so restoring the host values here only affects programs we spawn.
import os
for _k in list(os.environ):
    if _k.startswith('UT_ORIG_'):
        _name, _val = _k[len('UT_ORIG_'):], os.environ.pop(_k)
        if _val == '__UNSET__':
            os.environ.pop(_name, None)
        else:
            os.environ[_name] = _val
PY
cat > "$BUNDLE/bin/ubuntu-tweak" <<'LAUNCH'
#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
case "${1:-}" in
  install-daemon)
    exec "$HERE/bin/daemon-integration" install
    ;;
  remove-daemon)
    exec "$HERE/bin/daemon-integration" remove
    ;;
esac
if [ "${EUID:-$(id -u)}" -eq 0 ]; then
  echo "Do not run the Ubuntu Tweak GUI as root. Use install-daemon or remove-daemon for system integration." >&2
  exit 1
fi
. "$HERE/libexec/env.sh"
cd "$HERE/app"
exec "$HERE/pyenv/3.9.25/bin/python" "$HERE/app/ubuntu-tweak" "$@"
LAUNCH
chmod +x "$BUNDLE/bin/ubuntu-tweak"

cat > "$BUNDLE/bin/ubuntu-tweak-daemon" <<'LAUNCH'
#!/bin/bash
set -euo pipefail
export HOME=/root
export XDG_CACHE_HOME=/root/.cache
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
unset LD_LIBRARY_PATH PYTHONPATH PYTHONNOUSERSITE PYENV_ROOT \
  UT_BUNDLE_ROOT UT_ORIG_LD_LIBRARY_PATH UT_ORIG_PYTHONPATH \
  UT_ORIG_PYTHONNOUSERSITE UT_ORIG_PYENV_ROOT
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
. "$HERE/libexec/env.sh"
cd "$HERE/app"
exec "$HERE/pyenv/3.9.25/bin/python" "$HERE/app/data/ubuntu-tweak-daemon" "$@"
LAUNCH
chmod +x "$BUNDLE/bin/ubuntu-tweak-daemon"
install -m 0755 /src/build/docker/install-bundle-daemon.sh "$BUNDLE/bin/daemon-integration"

cat > "$BUNDLE/bin/ubuntu-tweak-shell" <<'LAUNCH'
#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
. "$HERE/libexec/env.sh"
exec "$HERE/pyenv/3.9.25/bin/python" "$@"
LAUNCH
chmod +x "$BUNDLE/bin/ubuntu-tweak-shell"
echo ">>> metadata"
cat > "$BUNDLE/BUILD_INFO.txt" <<EOF
name=$BUNDLE_NAME
built_on=$(date -u +%Y-%m-%dT%H:%M:%SZ)
builder_image=debian:bullseye
python=$($BUNDLE/pyenv/$PYVER/bin/python --version 2>&1)
EOF

UPDATE_CHANNEL=${UPDATE_CHANNEL:-stable}
UPDATE_REPO=${UPDATE_REPO:-AshleyJackson/ubuntu-tweak}
BUILD_COMMIT=${BUILD_COMMIT:-}
cat > "$BUNDLE/build-info.json" <<EOF
{
  "version": "0.8.8",
  "channel": "$UPDATE_CHANNEL",
  "commit": "$BUILD_COMMIT",
  "build_date": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "update_repo": "$UPDATE_REPO",
  "sentry_dsn": ""
}
EOF
cp "$BUNDLE/build-info.json" "$BUNDLE/app/build-info.json"

echo ">>> creating tarball"
tar -C "$OUT" -czf "$OUT/${BUNDLE_NAME}.tar.gz" "$BUNDLE_NAME"
echo "BUNDLE_READY=$OUT/${BUNDLE_NAME}.tar.gz"

echo ">>> creating self-extracting single-file launcher"
makeself --nox11 "$BUNDLE" "$OUT/${BINARY_NAME}.run" \
  "Ubuntu Tweak self-extracting bundle" ./bin/ubuntu-tweak
chmod +x "$OUT/${BINARY_NAME}.run"
echo "BINARY_READY=$OUT/${BINARY_NAME}.run"
