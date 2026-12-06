# BooTTY Roadmap

This file tracks BooTTY work. The "Roadmap and Status" section in
README.md is the upstream Ghostty roadmap. It does not track BooTTY work.

| # | Step                                  | Status         |
|:-:|---------------------------------------|:--------------:|
| 1 | macOS version                         | Done           |
| 2 | Linux installer                       | Done (`.deb`, AppImage) |
| 3 | macOS installer                       | Done (`.dmg`)  |

The macOS status and the open Linux tasks are in
[macos/bootty-port.md](macos/bootty-port.md).

## Installers

We need installers for Linux and macOS. Start this work after the
macOS version is complete.

- **Linux installer:** A `.deb` package first, then an AppImage. Each
  must include the desktop file, the icons and the metainfo file from
  `dist/linux`.
  - `.deb`: done. `dist/linux/make-deb.sh` makes it. See
    `dist/linux/README.md`.
  - AppImage: done. `dist/linux/make-appimage.sh` makes it. See
    `dist/linux/README.md`.
- **macOS installer:** A `.dmg` file. No code signing and no
  notarization. The install instructions must tell users how to open
  an unsigned app the first time.
