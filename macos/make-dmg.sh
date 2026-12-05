#!/bin/sh
# Make the BooTTY .dmg from the ReleaseLocal build.
#
# Build first:
#   zig build -Doptimize=ReleaseFast -Demit-macos-app=false
#   nu macos/build.nu --configuration ReleaseLocal
#
# Output: macos/build/bootty-<version>-macos.dmg
# The app is signed ad hoc only. It is not notarized.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
app="$here/build/ReleaseLocal/bootty.app"
if [ ! -d "$app" ]; then
    echo "error: $app does not exist. Build it first." >&2
    exit 1
fi

stage=$(mktemp -d)
trap 'rm -rf "$stage" "${vdir:-}"' EXIT
cp -R "$app" "$stage/"
ln -s /Applications "$stage/Applications"
copy="$stage/bootty.app"
plist="$copy/Contents/Info.plist"

# Xcode writes a placeholder version. Write the version of the build
# (for example 1.4.1-main+abc123def), the commit count as the build
# number and the commit for the About window.
# Run it in an empty folder, so that no file it writes goes into the .dmg.
vdir=$(mktemp -d)
version=$(cd "$vdir" && "$copy/Contents/MacOS/bootty" +version |
    sed -n '1s/^BooTTY //p')
if [ -z "$version" ]; then
    echo "error: cannot read the version of $app" >&2
    exit 1
fi
build=$(git -C "$here" rev-list --count HEAD)
commit=$(git -C "$here" rev-parse --short=9 HEAD)
/usr/libexec/PlistBuddy \
    -c "Set :CFBundleShortVersionString $version" \
    -c "Set :CFBundleVersion $build" \
    -c "Set :GhosttyCommit $commit" \
    "$plist"
# The Info.plist changed, so sign the app again (ad hoc, with the same
# entitlements).
codesign --force --sign - \
    --preserve-metadata=entitlements,requirements,flags,runtime "$copy"

# Use only letters, digits, dots and dashes in the file name.
safe=$(printf '%s' "$version" | tr -c 'A-Za-z0-9.-' '-')
dmg="$here/build/bootty-$safe-macos.dmg"

rm -f "$dmg"
hdiutil create -volname "BooTTY" -srcfolder "$stage" -ov \
    -format UDZO "$dmg" >/dev/null
echo "$dmg"
