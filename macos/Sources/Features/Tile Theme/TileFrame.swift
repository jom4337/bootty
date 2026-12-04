import SwiftUI
import GhosttyKit

// bootty: Tile decoration. Each tile (surface) can show a colored border and
// a title bar in the colors of its tile theme, so that tiles are easy to
// identify.
//
// Reference: src/apprt/gtk/class/tile_frame.zig and syncTileFrame in
// src/apprt/gtk/class/surface.zig.

extension Ghostty {
    /// The tile theme and the decoration colors of one surface.
    struct TileInfo: Equatable {
        /// The name of the tile theme, or nil for the configured colors.
        var themeName: String?
        var background = RGB(r: 0, g: 0, b: 0)
        var foreground = RGB(r: 255, g: 255, b: 255)
        var accent = RGB(r: 255, g: 255, b: 255)

        struct RGB: Equatable {
            var r: UInt8
            var g: UInt8
            var b: UInt8

            init(r: UInt8, g: UInt8, b: UInt8) {
                self.r = r
                self.g = g
                self.b = b
            }

            init(_ c: ghostty_config_color_s) {
                self.init(r: c.r, g: c.g, b: c.b)
            }

            var color: Color {
                Color(red: Double(r) / 255, green: Double(g) / 255, blue: Double(b) / 255)
            }

            /// Mix two colors. `t` = 0 gives `self`, `t` = 1 gives `other`.
            func mix(_ other: RGB, _ t: Double) -> RGB {
                func f(_ x: UInt8, _ y: UInt8) -> UInt8 {
                    let v = Double(x) + (Double(y) - Double(x)) * t
                    return UInt8(max(0, min(255, v.rounded())))
                }
                return RGB(r: f(r, other.r), g: f(g, other.g), b: f(b, other.b))
            }
        }

        /// Read the tile info of a surface from libghostty.
        init(surface: ghostty_surface_t?) {
            guard let surface else { return }

            let name = Ghostty.AllocatedString(ghostty_surface_tile_theme(surface)).string
            themeName = name.isEmpty ? nil : name

            var colors = ghostty_tile_colors_s()
            if ghostty_surface_tile_colors(surface, &colors) {
                background = RGB(colors.background)
                foreground = RGB(colors.foreground)
                accent = RGB(colors.accent)
            }
        }

        init() {}
    }
}

extension Ghostty.SurfaceView {
    /// bootty: Read the tile theme and colors again. Call this when the
    /// configuration of the surface changes.
    func refreshTileInfo() {
        let info = Ghostty.TileInfo(surface: surface)
        if info != tileInfo { tileInfo = info }
    }
}

// MARK: - Configuration

extension Ghostty.Config {
    /// See tile-decoration in Config.zig.
    enum TileDecoration: String {
        case never
        case splits
        case always
    }

    var tileDecoration: TileDecoration {
        let defaultValue = TileDecoration.splits
        guard let config = self.config else { return defaultValue }
        var v: UnsafePointer<Int8>?
        let key = "tile-decoration"
        guard ghostty_config_get(config, &v, key, UInt(key.lengthOfBytes(using: .utf8))),
              let ptr = v
        else { return defaultValue }
        return TileDecoration(rawValue: String(cString: ptr)) ?? defaultValue
    }

    var tileBorderWidth: CGFloat {
        guard let config = self.config else { return 3 }
        var v: UInt32 = 3
        let key = "tile-border-width"
        _ = ghostty_config_get(config, &v, key, UInt(key.lengthOfBytes(using: .utf8)))
        return CGFloat(v)
    }

    var tileTitleBar: Bool {
        guard let config = self.config else { return true }
        var v = true
        let key = "tile-title-bar"
        _ = ghostty_config_get(config, &v, key, UInt(key.lengthOfBytes(using: .utf8)))
        return v
    }
}

// MARK: - Views

extension Ghostty {
    /// Puts the tile title bar above `content` and draws the tile border
    /// over both.
    struct TileFrame<Content: View>: View {
        @ObservedObject var surfaceView: SurfaceView
        let isSplit: Bool
        let focused: Bool
        @ViewBuilder let content: () -> Content

        @EnvironmentObject private var ghostty: Ghostty.App

        var body: some View {
            let config = ghostty.config
            let show: Bool = switch config.tileDecoration {
            case .never: false
            case .splits: isSplit
            case .always: true
            }
            let showTitle = show && config.tileTitleBar
            let info = surfaceView.tileInfo

            VStack(spacing: 0) {
                if showTitle {
                    TileTitleBar(text: titleText(info), info: info, focused: focused)
                }
                content()
            }
            .overlay {
                if show {
                    // The focused tile has a solid border. An unfocused tile
                    // has a dim border, so the focused tile is easy to see.
                    TileBorder(
                        color: info.accent.color.opacity(focused ? 1.0 : 0.35),
                        width: config.tileBorderWidth)
                }
            }
        }

        private func titleText(_ info: TileInfo) -> String {
            let title = surfaceView.title
            guard let theme = info.themeName else { return title }
            return "\(title)  ·  \(theme)"
        }
    }

    /// A title bar at the top of a tile.
    struct TileTitleBar: View {
        let text: String
        let info: TileInfo
        let focused: Bool

        var body: some View {
            let background = focused ? info.accent : info.background.mix(info.accent, 0.25)
            let foreground = focused ? info.background : info.foreground

            Text(text)
                .font(.system(size: 12, weight: focused ? .bold : .regular))
                .foregroundColor(foreground.color)
                .lineLimit(1)
                .truncationMode(.tail)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal, 8)
                .padding(.vertical, 2)
                .background(background.color)
                .allowsHitTesting(false)
                .accessibilityHidden(true)
        }
    }

    /// A border around a tile. It does not get input.
    struct TileBorder: View {
        let color: Color
        let width: CGFloat

        var body: some View {
            if width > 0 {
                Rectangle()
                    .strokeBorder(color, lineWidth: width)
                    .allowsHitTesting(false)
            }
        }
    }
}
