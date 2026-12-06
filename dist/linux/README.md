# BooTTY Linux packages

This folder has the Linux desktop files of BooTTY and the scripts that
make the Linux packages.

## Release builds: use the Debian 13 container

A package needs the library versions of the system that builds it. So
make the release packages in a Debian 13 container (glibc 2.41, GTK
4.18, libadwaita 1.7), not on a new desktop system:

```sh
dist/linux/build-in-docker.sh
```

It makes the `.deb` and the AppImage in `dist/linux/build/`. You need
Docker. For the AppImage, you also need the tools in
`~/.local/opt/appimage-tools` (see below).

| Package | Needs | Works on (examples) |
|---|---|---|
| `.deb` | glibc 2.38, GTK 4.15.4, libadwaita 1.6 | Debian 13, Ubuntu 26.04, Pop!_OS 26.04 |
| AppImage | glibc 2.39 | Ubuntu 24.04, Linux Mint 22, Debian 13, Ubuntu 26.04 |

Ubuntu 24.04 and Linux Mint 22 cannot use the `.deb`: they have GTK 4.14
and libadwaita 1.5. BooTTY needs libadwaita 1.7. The AppImage has its
own copy of GTK and libadwaita.

## The .deb package

`make-deb.sh` builds BooTTY (ReleaseFast, `-Dcpu=baseline`) and makes
`dist/linux/build/bootty_<version>_<arch>.deb`.

```sh
dist/linux/make-deb.sh
```

You need Zig 0.17, the GTK build dependencies (see the README) and
`dpkg-dev` (for `dpkg-shlibdeps`).

### What the package does

- It installs BooTTY in `/opt/bootty`.
- It adds links in `/usr` for the program, the desktop file, the
  metainfo file, the icons, the D-Bus and systemd user services, the
  KDE and Nautilus menu entries and the shell completions.
- It does not put files in `/usr/share/terminfo`, `/usr/share/vim` or
  `/usr/share/bat`. The Ubuntu `ghostty` package uses these paths. So
  you can install `bootty` and `ghostty` together.
- BooTTY finds its terminfo in `/opt/bootty/share/terminfo` and sets
  `TERMINFO` for its shells.
- `Depends` comes from `dpkg-shlibdeps`. The package needs the library
  versions of the system that built it.

### Which systems

The package works on the release that built it and on newer releases.
For example, a build on Pop!_OS 26.04 needs glibc 2.43 and GTK 4.21.5.
A build in the Debian 13 container (see above) works on more systems.

### Test the package

```sh
sudo apt install ./dist/linux/build/bootty_*_amd64.deb
bootty +version
sudo apt remove bootty
```

`sudo` programs (for example `sudo vim`) do not see the `TERMINFO` of
BooTTY. If they show terminal errors, copy the terminfo:

```sh
sudo mkdir -p /etc/terminfo/x
sudo cp /opt/bootty/share/terminfo/x/xterm-ghostty /etc/terminfo/x/
```

## The AppImage

`make-appimage.sh` builds BooTTY and makes
`dist/linux/build/bootty-<version>-<arch>.AppImage`.

```sh
dist/linux/make-appimage.sh
```

You need Zig 0.17, the GTK build dependencies, `glib-compile-schemas`
and three tools in `~/.local/opt/appimage-tools` (or in the folder in
`APPIMAGE_TOOLS`):

- `linuxdeploy-x86_64.AppImage` (github.com/linuxdeploy/linuxdeploy)
- `linuxdeploy-plugin-gtk.sh` (github.com/linuxdeploy/linuxdeploy-plugin-gtk)
- `appimagetool-x86_64.AppImage` (github.com/AppImage/appimagetool)

### What the AppImage does

- It bundles GTK 4, libadwaita, GLib and the other libraries. It does
  not bundle glibc and the graphics drivers. It needs the glibc version
  of the system that built it, or newer.
- `appimage/AppRun` starts BooTTY. It sets `XDG_DATA_DIRS`,
  `GSETTINGS_SCHEMA_DIR`, `GTK_PATH`, `GTK_EXE_PREFIX`, `GTK_DATA_PREFIX`
  and `GDK_PIXBUF_MODULE_FILE` for the bundled GTK. It saves the old
  values in `BOOTTY_APPIMAGE_OLD_*`.
- BooTTY gives the old values back to its shells
  (`restoreAppImageEnv` in `src/apprt/gtk/class/surface.zig`). It also
  removes `APPDIR`, `APPIMAGE`, `ARGV0` and `OWD`. So the programs in
  the terminal do not use the bundled GTK files.
- The script does not use the AppRun hook of the GTK plugin. That hook
  sets `GDK_BACKEND=x11` and `GTK_THEME`.
- The script keeps only the `org.gtk.gtk4.*` schemas. The GTK plugin
  copies all schemas and overrides of the build system.
- The AppImage has no desktop integration. To add BooTTY to the app
  menu, use a tool such as Gear Lever or AppImageLauncher.

### Test the AppImage

```sh
chmod +x dist/linux/build/bootty-*.AppImage
env -u GHOSTTY_RESOURCES_DIR -u TERMINFO dist/linux/build/bootty-*.AppImage
```

In the new window, `env | grep -E 'APPIMAGE|APPDIR|GSETTINGS'` must
show nothing. `XDG_DATA_DIRS` must not contain `/tmp/.mount_`.
