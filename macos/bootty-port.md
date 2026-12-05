# BooTTY on macOS: status and handoff

This file records the state of the macOS port of BooTTY. It also lists
the Linux tasks for Ren. Read it before you work on either platform.

## Status

The macOS version is complete. It has the same tile features as the
Linux (GTK) version. The first `.dmg` is on the GitHub and Forgejo
release pages. It is not signed and not notarized.

| Feature | macOS file | Linux reference |
|---|---|---|
| Theme picker (popover, search, live preview) | `Sources/Features/Tile Theme/TileThemePicker.swift` | `src/apprt/gtk/class/tile_theme_dialog.zig` |
| Tile border and title bar | `Sources/Features/Tile Theme/TileFrame.swift` | `src/apprt/gtk/class/tile_frame.zig` |
| Menu items (View menu, context menu) | `Sources/Features/Tile Theme/TileThemeMenu.swift` | GTK menus |
| Command palette entries | from the core list in `src/input/command.zig` | same |
| App name, icon, About window | `Ghostty.xcodeproj`, `Sources/Features/About/AboutView.swift` | `src/apprt/gtk/class/window.zig` |

### Shared code that the macOS port added

- `src/apprt/embedded.zig`: C functions for Swift:
  `ghostty_surface_tile_theme`, `ghostty_surface_set_tile_theme`,
  `ghostty_surface_tile_colors` and `ghostty_tile_theme_list`. The GTK
  build does not compile this file.
- `src/config/tile_theme.zig`: `Colors.fromConfig`. This computes the
  accent color of a tile with the same rules as `tile_frame.zig`: the
  most saturated palette color (1–6, 9–14) with a contrast of 3.0 or
  more against the background, otherwise the foreground. It has tests.
  The GTK code can use it too (see Linux task 2).
- `src/build/GhosttyXcodebuild.zig`: the app is `bootty.app` with the
  executable `bootty`.
- `images/bootty/make_macos_icon.py`: makes `images/bootty/bootty.icon`
  (Icon Composer) and the `AppIconImage` images from `make_icon.py`.

### Names and IDs on macOS

- Bundle: `bootty.app`. Executable: `bootty`.
- Bundle ID: `io.github.jom4337.bootty` (debug build:
  `io.github.jom4337.bootty.debug`).
- The menu bar shows "BooTTY". This name comes from
  `Sources/App/en.lproj/InfoPlist.strings`, because Xcode sets
  `CFBundleName` to the product name.
- The Swift module name stays `Ghostty`. The `.xib` files and the tests
  use it.
- `TERM=xterm-ghostty` and the `GHOSTTY_*` environment variables do not
  change.
- Config: `~/.config/bootty/config.ghostty` and
  `~/Library/Application Support/io.github.jom4337.bootty/config.ghostty`.
  BooTTY → Settings… (Cmd+,) opens the Application Support file.

### Differences from the Linux version

- A double-click in the theme picker commits. A single click only
  previews. (On Linux, a single click commits.)
- Only the tile focus dims a tile. The window focus does not, so the
  picker does not dim the tile that it previews.
- The search field can show no cursor until you click it, because
  AppKit does not make a popover the key window. Typing still works.
- Sparkle updates are off, because the feed is the Ghostty feed. "Check
  for Updates" tells the user to get new versions from GitHub.
- Debug builds show the BooTTY icon, not the Ghostty Blueprint icon.

## Build the macOS app

You need Xcode (with the Metal Toolchain), Zig 0.17 and Nushell.

```sh
# Debug build
zig build -Demit-macos-app=false
nu macos/build.nu
open macos/build/Debug/bootty.app

# Release build and .dmg
zig build -Doptimize=ReleaseFast -Demit-macos-app=false
nu macos/build.nu --configuration ReleaseLocal
macos/make-dmg.sh
```

`macos/make-dmg.sh` writes `macos/build/bootty-<version>-macos.dmg`.

## Linux tasks for Ren

These tasks need a Linux build. Do them on Linux and test them there.

1. **User's guide, macOS chapter.** The macOS version and the `.dmg`
   now exist. In `docs/guide/build_guide.py`:
   - Remove the "preview" warning from the macOS cheat sheet.
   - Replace the "build from source" install text for macOS with the
     `.dmg` steps. Use the first-start steps in "Open the unsigned app
     the first time" below.
   - Check the macOS keys and the config path against this file.
   - Build the guide again and publish it.
2. **Accent color in one place (optional).** `tile_theme.Colors.fromConfig`
   in `src/config/tile_theme.zig` has the same accent rules as
   `tile_frame.zig`. The GTK code can call it, so that both platforms
   always agree. Run `zig build test -Dtest-filter=tile` after the change.
3. **Known gap: `tile-theme-new` in the GTK frame.** The GTK surface
   uses the app config when it starts (`src/apprt/gtk/class/surface.zig`,
   near the surface init). So a tile that gets its theme from
   `tile-theme-new` can show the base colors in its border and title
   bar until the config changes. Check this and fix it if it is real.
   The macOS port computes the colors on demand, so it does not have
   this problem.
4. **Linux installers.** The `.deb` and the AppImage are the next
   roadmap steps (see `ROADMAP.md`).
5. **GitHub Actions workflows.** The workflows in `.github/workflows`
   come from Ghostty. Most of them use the runners
   `namespace-profile-ghostty-*`, which only the Ghostty project has. In
   this fork, the "Test" runs stay "queued" forever after each push, and
   each cancelled "Test" run starts a "Release Tip" run that skips. On
   2026-12-05 all stuck runs were force-cancelled
   (`gh api -X POST repos/jom4337/bootty/actions/runs/<id>/force-cancel`).
   Decide what BooTTY needs and change the workflows:
   - Remove or turn off the workflows that BooTTY does not use (for
     example the vouch, milestone, snap, flatpak, release-tip and
     publish-tag workflows).
   - For the tests, use GitHub runners (`ubuntu-latest`,
     `macos-latest`) or turn the workflow off. The macOS tests need the
     Metal Toolchain.
   - Release tags: `release-tag.yml` reacts to `v1.2.3` tags and
     `release-lib-vt.yml` to `vt-1.2.3` tags. BooTTY uses tags such as
     `bootty-1.4.1-macos.1`, which do not start them.
   - Until then, you can turn off Actions in the GitHub repository
     settings (Settings → Actions → General).

## Open the unsigned app the first time

The `.dmg` is not signed and not notarized. macOS blocks it the first
time.

1. Open the `.dmg` and drag `bootty.app` to Applications.
2. Double-click `bootty.app`. macOS shows a warning. Click **Done**.
3. Open **System Settings → Privacy & Security**. Scroll down to the
   message about bootty and click **Open Anyway**. Enter your password.
4. Click **Open Anyway** in the next dialog.

Or, in Terminal:

```sh
xattr -dr com.apple.quarantine /Applications/bootty.app
```
