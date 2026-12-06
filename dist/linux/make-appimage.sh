#!/bin/sh
# Make the BooTTY AppImage.
#
# Run it from any folder of the repository:
#   dist/linux/make-appimage.sh
#
# Needs: zig, glib-compile-schemas and these tools in $APPIMAGE_TOOLS
# (default ~/.local/opt/appimage-tools):
#   linuxdeploy-x86_64.AppImage   github.com/linuxdeploy/linuxdeploy
#   linuxdeploy-plugin-gtk.sh     github.com/linuxdeploy/linuxdeploy-plugin-gtk
#   appimagetool-x86_64.AppImage  github.com/AppImage/appimagetool
#
# Output: dist/linux/build/bootty-<version>-<arch>.AppImage
#
# The AppImage bundles GTK 4, libadwaita and the other libraries, but not
# glibc. It needs the glibc version of the system that builds it, or newer.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
out="$here/build"
tools=${APPIMAGE_TOOLS:-$HOME/.local/opt/appimage-tools}
arch=$(uname -m)

for tool in "linuxdeploy-$arch.AppImage" linuxdeploy-plugin-gtk.sh \
    "appimagetool-$arch.AppImage"; do
    if [ ! -x "$tools/$tool" ]; then
        echo "error: $tools/$tool does not exist or is not executable" >&2
        exit 1
    fi
done

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
appdir="$work/AppDir"

echo "Building BooTTY (ReleaseFast)..."
(cd "$repo" && DESTDIR="$appdir" zig build \
    --prefix /usr \
    -Doptimize=ReleaseFast \
    -Dcpu=baseline \
    -Dpie=true)

exe="$appdir/usr/bin/bootty"
version=$(cd "$work" && "$exe" +version | sed -n '1s/^BooTTY //p')
if [ -z "$version" ]; then
    echo "error: cannot read the version of $exe" >&2
    exit 1
fi

# Copy the libraries and the GTK files into the AppDir. The tools are
# AppImages too: extract and run them, so that they need no FUSE.
echo "Bundling the libraries..."
(cd "$work" && PATH="$tools:$PATH" DEPLOY_GTK_VERSION=4 \
    APPIMAGE_EXTRACT_AND_RUN=1 "$tools/linuxdeploy-$arch.AppImage" \
    --appdir "$appdir" \
    --plugin gtk \
    --executable "$exe" \
    --desktop-file "$appdir/usr/share/applications/io.github.jom4337.bootty.desktop" \
    --icon-file "$appdir/usr/share/icons/hicolor/256x256/apps/io.github.jom4337.bootty.png" \
    >"$work/linuxdeploy.log" 2>&1) || {
    cat "$work/linuxdeploy.log" >&2
    exit 1
}

# Use the BooTTY entry point, not the hook of the GTK plugin. The plugin
# hook sets GDK_BACKEND=x11 and GTK_THEME, and the shells in BooTTY would
# get all of its variables.
rm -rf "$appdir/apprun-hooks" "$appdir/AppRun" "$appdir/AppRun.wrapped"
cp "$here/appimage/AppRun" "$appdir/AppRun"
chmod 755 "$appdir/AppRun"

# Keep only the GTK schemas. The plugin copies all schemas and overrides
# of the build system.
schemas="$appdir/usr/share/glib-2.0/schemas"
find "$schemas" -type f ! -name 'org.gtk.gtk4.*.gschema.xml' -delete
glib-compile-schemas "$schemas"

# Use only letters, digits, dots and dashes in the file name.
safe=$(printf '%s' "$version" | tr -c 'A-Za-z0-9.-' '-')
mkdir -p "$out"
image="$out/bootty-$safe-$arch.AppImage"
rm -f "$image"
echo "Making the AppImage..."
(cd "$work" && ARCH="$arch" APPIMAGE_EXTRACT_AND_RUN=1 \
    "$tools/appimagetool-$arch.AppImage" --no-appstream "$appdir" "$image" \
    >"$work/appimagetool.log" 2>&1) || {
    cat "$work/appimagetool.log" >&2
    exit 1
}
echo "$image"
