#!/bin/sh
# Make the BooTTY .deb and AppImage in a Debian 13 container.
#
# Packages from a newer system need newer libraries. This script builds
# on Debian 13 (glibc 2.41, GTK 4.18, libadwaita 1.7), so the packages
# work on Debian 13, Ubuntu 26.04 and newer.
#
# Run it from any folder of the repository, on a computer with Docker:
#   dist/linux/build-in-docker.sh
#
# The AppImage needs the tools in $APPIMAGE_TOOLS (default
# ~/.local/opt/appimage-tools). See dist/linux/README.md. Without the
# tools, the script makes only the .deb.
#
# Output: dist/linux/build/
set -eu

here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
tools=${APPIMAGE_TOOLS:-$HOME/.local/opt/appimage-tools}
cache=${BOOTTY_ZIG_CACHE:-$HOME/.cache/bootty-docker-zig}
image=bootty-build:debian13

docker build -q -t "$image" "$here/docker" >/dev/null

mkdir -p "$cache"
targets="dist/linux/make-deb.sh"
tool_mount=""
if [ -d "$tools" ]; then
    targets="$targets && dist/linux/make-appimage.sh"
    tool_mount="-v $tools:/tools:ro"
else
    echo "note: $tools does not exist, making only the .deb" >&2
fi

# Run as the current user, so that the files in the repository are not
# owned by root. HOME and the Zig cache are outside the repository.
# shellcheck disable=SC2086
docker run --rm \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp/home \
    -e ZIG_GLOBAL_CACHE_DIR=/zig-cache \
    -e APPIMAGE_TOOLS=/tools \
    -v "$repo:/src" \
    -v "$cache:/zig-cache" \
    $tool_mount \
    -w /src \
    "$image" \
    sh -c "mkdir -p /tmp/home && git config --global --add safe.directory /src && $targets"
