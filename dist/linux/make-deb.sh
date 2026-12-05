#!/bin/sh
# Make the BooTTY .deb package.
#
# The package installs BooTTY in /opt/bootty and adds links in /usr for
# the program, the desktop file, the icons, the D-Bus and systemd
# services and the shell completions. BooTTY then does not share files
# with the Ubuntu "ghostty" package, so both can be installed together.
#
# Run it from any folder of the repository:
#   dist/linux/make-deb.sh
#
# Needs: zig, dpkg-deb, dpkg-shlibdeps (package dpkg-dev).
# Output: dist/linux/build/bootty_<version>_<arch>.deb
#
# The package depends on the library versions of the system that builds
# it. Build it on the oldest release that it must support.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
out="$here/build"
prefix=/opt/bootty

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
root="$work/root"

# Build and install into the package root. -Dcpu=baseline makes a
# program that runs on all x86-64 (or aarch64) computers, not only on
# computers like this one.
echo "Building BooTTY (ReleaseFast)..."
(cd "$repo" && DESTDIR="$root" zig build \
    --prefix "$prefix" \
    -Doptimize=ReleaseFast \
    -Dcpu=baseline \
    -Dpie=true)

exe="$root$prefix/bin/bootty"

# The version of the build, for example 1.4.1-main+abc123def.
# Run it in an empty folder, so that it writes no files in the repo.
version=$(cd "$work" && "$exe" +version | sed -n '1s/^BooTTY //p')
if [ -z "$version" ]; then
    echo "error: cannot read the version of $exe" >&2
    exit 1
fi

# Debian version: 1.4.1-main+abc123def becomes 1.4.1~main.<count>.gabc123def.
# The commit count makes newer builds sort higher.
count=$(git -C "$repo" rev-list --count HEAD)
base=${version%%-*}
rest=${version#"$base"}
channel=$(printf '%s' "$rest" | sed -n 's/^-\([A-Za-z0-9]*\).*/\1/p')
commit=$(printf '%s' "$version" | sed -n 's/.*+\([0-9a-f]*\)$/\1/p')
if [ -n "$channel" ]; then
    debver="$base~$channel.$count.g$commit"
else
    debver="$base"
fi
arch=$(dpkg --print-architecture)

# Links in /usr, so that the desktop, D-Bus, systemd and the shells
# find BooTTY.
link() {
    # link <path under the prefix> <path under /usr>
    mkdir -p "$root$(dirname "$2")"
    ln -s "$prefix/$1" "$root$2"
}
link bin/bootty /usr/bin/bootty
link share/applications/io.github.jom4337.bootty.desktop \
    /usr/share/applications/io.github.jom4337.bootty.desktop
link share/metainfo/io.github.jom4337.bootty.metainfo.xml \
    /usr/share/metainfo/io.github.jom4337.bootty.metainfo.xml
link share/dbus-1/services/io.github.jom4337.bootty.service \
    /usr/share/dbus-1/services/io.github.jom4337.bootty.service
link share/systemd/user/app-io.github.jom4337.bootty.service \
    /usr/lib/systemd/user/app-io.github.jom4337.bootty.service
link share/kio/servicemenus/io.github.jom4337.bootty.desktop \
    /usr/share/kio/servicemenus/io.github.jom4337.bootty.desktop
link share/nautilus-python/extensions/bootty.py \
    /usr/share/nautilus-python/extensions/bootty.py
link share/bash-completion/completions/bootty.bash \
    /usr/share/bash-completion/completions/bootty
link share/zsh/site-functions/_bootty \
    /usr/share/zsh/vendor-completions/_bootty
link share/fish/vendor_completions.d/bootty.fish \
    /usr/share/fish/vendor_completions.d/bootty.fish
for icon in "$root$prefix"/share/icons/hicolor/*/apps/io.github.jom4337.bootty.png; do
    rel=${icon#"$root$prefix/"}
    link "$rel" "/usr/$rel"
done

# Library dependencies, from the libraries that the program uses.
mkdir -p "$work/src/debian"
printf 'Source: bootty\n\nPackage: bootty\nArchitecture: any\n' \
    >"$work/src/debian/control"
depends=$(cd "$work/src" && dpkg-shlibdeps -O "$exe" 2>/dev/null |
    sed -n 's/^shlibs:Depends=//p')
if [ -z "$depends" ]; then
    echo "error: dpkg-shlibdeps found no dependencies" >&2
    exit 1
fi

size=$(du -sk "$root" | cut -f1)
mkdir -p "$root/DEBIAN"
cat >"$root/DEBIAN/control" <<EOF
Package: bootty
Version: $debver
Architecture: $arch
Maintainer: BooTTY <https://github.com/jom4337/bootty/issues>
Installed-Size: $size
Depends: $depends
Section: x11
Priority: optional
Homepage: https://github.com/jom4337/bootty
Description: Ghostty terminal with a color theme for each tile
 BooTTY is a fork of the Ghostty terminal emulator. Each tile (split)
 can have its own color theme, with a theme picker, a colored border
 and a title bar. BooTTY is not a product of the Ghostty project.
EOF

# Update the icon cache and the desktop database after a change.
for script in postinst postrm; do
    cat >"$root/DEBIAN/$script" <<'EOF'
#!/bin/sh
set -e
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
EOF
    chmod 755 "$root/DEBIAN/$script"
done

mkdir -p "$out"
deb="$out/bootty_${debver}_${arch}.deb"
rm -f "$deb"
dpkg-deb --root-owner-group -Zxz --build "$root" "$deb" >/dev/null
echo "$deb"
