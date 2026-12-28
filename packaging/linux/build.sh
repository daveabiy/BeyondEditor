#!/usr/bin/env bash
set -euo pipefail
version=$1
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
pkg=$stage/deb
app=$stage/AppDir
mkdir -p "$pkg"/{DEBIAN,opt,usr/bin,usr/share/{applications,pixmaps,doc/beyondeditor-studio}} "$app"
cp -a dist/BeyondEditor "$pkg/opt/"
ln -s /opt/BeyondEditor/BeyondEditor "$pkg/usr/bin/BeyondEditor"
cp packaging/linux/beyondeditor.desktop "$pkg/usr/share/applications/"
cp packaging/linux/beyondeditor.svg "$pkg/usr/share/pixmaps/"
cat NOTICE LICENSE > "$pkg/usr/share/doc/beyondeditor-studio/copyright"
cat > "$pkg/DEBIAN/control" <<CONTROL
Package: beyondeditor-studio
Version: $version
Architecture: amd64
Maintainer: BeyondEditor contributors <daveabiy@users.noreply.github.com>
Section: editors
Priority: optional
Depends: gir1.2-gtk-3.0, gir1.2-webkit2-4.1, libgtk-3-0, libwebkit2gtk-4.1-0
Recommends: bubblewrap
Description: Local-first scientific manuscript editor
CONTROL
dpkg-deb --root-owner-group -Zxz -z4 --build "$pkg" "dist/beyondeditor-studio_${version}_amd64.deb"
cp packaging/linux/beyondeditor.{desktop,svg} "$app/"
mv "$pkg/opt/BeyondEditor" "$app/"
cat > "$app/AppRun" <<'RUN'
#!/bin/sh
exec "$(dirname "$0")/BeyondEditor/BeyondEditor" "$@"
RUN
chmod +x "$app/AppRun"
runtime=${APPIMAGE_RUNTIME:-$stage/runtime}
if [[ ! -f $runtime ]]; then
  curl -fsSL https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o "$runtime"
fi
echo "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  $runtime" | sha256sum -c -
out=dist/BeyondEditor-Studio-$version-Linux-x86_64.AppImage
mksquashfs "$app" "$stage/fs" -noappend -all-root -comp zstd -processors 2 -quiet
cat "$runtime" "$stage/fs" > "$out"
chmod +x "$out"
