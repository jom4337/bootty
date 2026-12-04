# bootty Roadmap

This file tracks bootty work. The "Roadmap and Status" section in
README.md is the upstream Ghostty roadmap. It does not track bootty work.

| # | Step                                  | Status         |
|:-:|---------------------------------------|:--------------:|
| 1 | macOS version                         | In progress    |
| 2 | Linux installer                       | Not started    |
| 3 | macOS installer                       | Not started    |

## Installers

We need installers for Linux and macOS. Start this work after the
macOS version is complete.

- **Linux installer:** A `.deb` package first, then an AppImage. Each
  must include the desktop file, the icons and the metainfo file from
  `dist/linux`.
- **macOS installer:** A `.dmg` file. No code signing and no
  notarization. The install instructions must tell users how to open
  an unsigned app the first time.
