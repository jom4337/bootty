import AppKit
import GhosttyKit

// bootty: Menu items for tile themes. The items go into the View menu after
// "Change Terminal Title..." and into the context menu of a terminal. They
// use the responder chain, so they act on the focused surface.

/// One tile theme menu item.
struct TileThemeMenuItem {
    let title: String
    let selector: Selector
    /// The keybind action. The menu shows the keybind of this action from
    /// the configuration, if there is one.
    let action: String
    let symbol: String

    static let all: [TileThemeMenuItem] = [
        .init(
            title: "Change Tile Theme…",
            selector: #selector(Ghostty.SurfaceView.changeTileTheme(_:)),
            action: "prompt_tile_theme",
            symbol: "paintpalette"),
        .init(
            title: "Next Tile Theme",
            selector: #selector(Ghostty.SurfaceView.nextTileTheme(_:)),
            action: "cycle_tile_theme:next",
            symbol: "chevron.forward"),
        .init(
            title: "Previous Tile Theme",
            selector: #selector(Ghostty.SurfaceView.previousTileTheme(_:)),
            action: "cycle_tile_theme:previous",
            symbol: "chevron.backward"),
        .init(
            title: "Random Tile Theme",
            selector: #selector(Ghostty.SurfaceView.randomTileTheme(_:)),
            action: "cycle_tile_theme:random",
            symbol: "shuffle"),
        .init(
            title: "Reset Tile Theme",
            selector: #selector(Ghostty.SurfaceView.resetTileTheme(_:)),
            action: "set_tile_theme:",
            symbol: "arrow.uturn.backward"),
    ]

    func makeMenuItem() -> NSMenuItem {
        let item = NSMenuItem(title: title, action: selector, keyEquivalent: "")
        item.setImageIfDesired(systemSymbolName: symbol)
        return item
    }

    /// Insert all items into the menu of `anchor`, after `anchor`. Returns
    /// each new menu item with its keybind action, so that the caller can
    /// show the keybinds.
    @MainActor
    static func install(after anchor: NSMenuItem?) -> [(action: String, item: NSMenuItem)] {
        guard let anchor, let menu = anchor.menu else { return [] }
        var index = menu.index(of: anchor) + 1
        var result: [(action: String, item: NSMenuItem)] = []
        for entry in all {
            let item = entry.makeMenuItem()
            menu.insertItem(item, at: index)
            index += 1
            result.append((entry.action, item))
        }
        return result
    }
}

// MARK: - Menu handlers

extension Ghostty.SurfaceView {
    @IBAction func changeTileTheme(_ sender: Any?) {
        promptTileTheme()
    }

    @IBAction func nextTileTheme(_ sender: Any?) {
        performTileThemeAction("cycle_tile_theme:next")
    }

    @IBAction func previousTileTheme(_ sender: Any?) {
        performTileThemeAction("cycle_tile_theme:previous")
    }

    @IBAction func randomTileTheme(_ sender: Any?) {
        performTileThemeAction("cycle_tile_theme:random")
    }

    @IBAction func resetTileTheme(_ sender: Any?) {
        guard let surface else { return }
        // An empty name removes the tile theme.
        if !ghostty_surface_set_tile_theme(surface, "", 0) {
            Ghostty.logger.warning("unable to reset tile theme")
        }
    }

    private func performTileThemeAction(_ action: String) {
        guard let surface else { return }
        if !ghostty_surface_binding_action(surface, action, UInt(action.lengthOfBytes(using: .utf8))) {
            Ghostty.logger.warning("action failed action=\(action, privacy: .public)")
        }
    }
}
