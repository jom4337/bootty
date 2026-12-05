# BooTTY Linux packages

This folder has the Linux desktop files of BooTTY and the scripts that
make the Linux packages.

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
A build on Pop!_OS 26.04 needs glibc 2.43 and GTK 4.21.5, so it works on
Ubuntu 26.04 and Pop!_OS 26.04. For older releases, build the package
on the older release.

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

Not done yet. See `ROADMAP.md`.
