//! bootty: Tile decoration widgets. Each tile (surface) can show a colored
//! border and a title bar in the colors of its tile theme, so that tiles
//! are easy to identify.
const std = @import("std");
const gdk = @import("gdk");
const glib = @import("glib");
const gobject = @import("gobject");
const graphene = @import("graphene");
const gtk = @import("gtk");

const configpkg = @import("../../../config.zig");
const Common = @import("../class.zig").Common;

const log = std.log.scoped(.gtk_ghostty_tile_frame);

/// The colors of a tile, from its (themed) configuration.
pub const Colors = struct {
    background: configpkg.Config.Color,
    foreground: configpkg.Config.Color,
    accent: configpkg.Config.Color,

    /// Calculate the tile colors from a configuration. The accent color is
    /// the most saturated color of the normal and bright palette colors
    /// that has good contrast with the background. If no palette color
    /// has good contrast, the accent is the foreground color.
    pub fn fromConfig(config: *const configpkg.Config) Colors {
        const bg = config.background;
        const fg = config.foreground;

        var best: ?configpkg.Config.Color = null;
        var best_score: f64 = 0;
        const candidates = [_]u8{ 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14 };
        for (candidates) |i| {
            const rgb = config.palette.value[i];
            const c: configpkg.Config.Color = .{ .r = rgb.r, .g = rgb.g, .b = rgb.b };
            if (contrast(c, bg) < 3.0) continue;
            const score = saturation(c);
            if (best == null or score > best_score) {
                best = c;
                best_score = score;
            }
        }

        return .{
            .background = bg,
            .foreground = fg,
            .accent = best orelse fg,
        };
    }
};

fn channel(v: u8) f64 {
    const c = @as(f64, @floatFromInt(v)) / 255.0;
    return if (c <= 0.03928) c / 12.92 else std.math.pow(f64, (c + 0.055) / 1.055, 2.4);
}

fn luminance(c: configpkg.Config.Color) f64 {
    return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);
}

/// WCAG contrast ratio of two colors (1 to 21).
fn contrast(a: configpkg.Config.Color, b: configpkg.Config.Color) f64 {
    const la = luminance(a);
    const lb = luminance(b);
    return (@max(la, lb) + 0.05) / (@min(la, lb) + 0.05);
}

/// HSV saturation of a color (0 to 1).
fn saturation(c: configpkg.Config.Color) f64 {
    const max: f64 = @floatFromInt(@max(c.r, @max(c.g, c.b)));
    const min: f64 = @floatFromInt(@min(c.r, @min(c.g, c.b)));
    if (max == 0) return 0;
    return (max - min) / max;
}

pub fn rgba(c: configpkg.Config.Color, alpha: f32) gdk.RGBA {
    return .{
        .f_red = @as(f32, @floatFromInt(c.r)) / 255.0,
        .f_green = @as(f32, @floatFromInt(c.g)) / 255.0,
        .f_blue = @as(f32, @floatFromInt(c.b)) / 255.0,
        .f_alpha = alpha,
    };
}

/// Mix two colors. `t` = 0 gives `a`, `t` = 1 gives `b`.
pub fn mix(a: configpkg.Config.Color, b: configpkg.Config.Color, t: f32) configpkg.Config.Color {
    const f = struct {
        fn f(x: u8, y: u8, w: f32) u8 {
            const xf: f32 = @floatFromInt(x);
            const yf: f32 = @floatFromInt(y);
            return @intFromFloat(@round(xf + (yf - xf) * w));
        }
    }.f;
    return .{ .r = f(a.r, b.r, t), .g = f(a.g, b.g, t), .b = f(a.b, b.b, t) };
}

/// A border around a tile. It is an overlay and does not get input.
pub const TileBorder = extern struct {
    const Self = @This();
    parent_instance: Parent,
    pub const Parent = gtk.Widget;
    pub const getGObjectType = gobject.ext.defineClass(Self, .{
        .name = "GhosttyTileBorder",
        .instanceInit = &init,
        .classInit = &Class.init,
        .parent_class = &Class.parent,
        .private = .{ .Type = Private, .offset = &Private.offset },
    });

    const Private = struct {
        color: gdk.RGBA = .{ .f_red = 0, .f_green = 0, .f_blue = 0, .f_alpha = 0 },
        width: f32 = 0,
        pub var offset: c_int = 0;
    };

    fn init(self: *Self, _: *Class) callconv(.c) void {
        const widget = self.as(gtk.Widget);
        widget.setCanTarget(0);
        widget.setCanFocus(0);
        widget.setFocusable(0);
    }

    /// Set the border color and width. A width of 0 hides the border.
    pub fn update(self: *Self, color: gdk.RGBA, width: f32) void {
        const priv = self.private();
        priv.color = color;
        priv.width = width;
        self.as(gtk.Widget).setVisible(@intFromBool(width > 0));
        self.as(gtk.Widget).queueDraw();
    }

    fn snapshot(self: *Self, snap: *gtk.Snapshot) callconv(.c) void {
        const priv = self.private();
        const widget = self.as(gtk.Widget);
        const w: f32 = @floatFromInt(widget.getWidth());
        const h: f32 = @floatFromInt(widget.getHeight());
        const b = priv.width;
        if (b <= 0 or w <= 2 * b or h <= 2 * b) return;

        const rects = [_]graphene.Rect{
            .{ .f_origin = .{ .f_x = 0, .f_y = 0 }, .f_size = .{ .f_width = w, .f_height = b } },
            .{ .f_origin = .{ .f_x = 0, .f_y = h - b }, .f_size = .{ .f_width = w, .f_height = b } },
            .{ .f_origin = .{ .f_x = 0, .f_y = b }, .f_size = .{ .f_width = b, .f_height = h - 2 * b } },
            .{ .f_origin = .{ .f_x = w - b, .f_y = b }, .f_size = .{ .f_width = b, .f_height = h - 2 * b } },
        };
        for (&rects) |*r| snap.appendColor(&priv.color, r);
    }

    const C = Common(Self, Private);
    pub const as = C.as;
    pub const ref = C.ref;
    pub const unref = C.unref;
    const private = C.private;

    pub const Class = extern struct {
        parent_class: Parent.Class,
        var parent: *Parent.Class = undefined;
        pub const Instance = Self;

        fn init(class: *Class) callconv(.c) void {
            gtk.Widget.Class.setCssName(class.as(gtk.Widget.Class), "ghostty-tile-border");
            gtk.Widget.virtual_methods.snapshot.implement(class, &snapshot);
        }

        pub const as = C.Class.as;
    };
};

/// A title bar at the top of a tile. It shows a label on a colored
/// background.
pub const TileTitleBar = extern struct {
    const Self = @This();
    parent_instance: Parent,
    pub const Parent = gtk.Widget;
    pub const getGObjectType = gobject.ext.defineClass(Self, .{
        .name = "GhosttyTileTitleBar",
        .instanceInit = &init,
        .classInit = &Class.init,
        .parent_class = &Class.parent,
        .private = .{ .Type = Private, .offset = &Private.offset },
    });

    const Private = struct {
        label: ?*gtk.Label = null,
        background: gdk.RGBA = .{ .f_red = 0, .f_green = 0, .f_blue = 0, .f_alpha = 0 },
        pub var offset: c_int = 0;
    };

    fn init(self: *Self, _: *Class) callconv(.c) void {
        const widget = self.as(gtk.Widget);
        widget.setLayoutManager(gtk.BinLayout.new().as(gtk.LayoutManager));
        widget.setCanFocus(0);
        widget.setFocusable(0);

        const label = gtk.Label.new(null);
        label.setXalign(0);
        label.setEllipsize(.end);
        label.setSingleLineMode(1);
        const lw = label.as(gtk.Widget);
        lw.setMarginStart(8);
        lw.setMarginEnd(8);
        lw.setMarginTop(2);
        lw.setMarginBottom(2);
        lw.setParent(widget);
        self.private().label = label;
    }

    /// Set the colors and the text of the title bar.
    pub fn update(
        self: *Self,
        background: gdk.RGBA,
        foreground: configpkg.Config.Color,
        bold: bool,
        text: [:0]const u8,
    ) void {
        const priv = self.private();
        priv.background = background;

        const escaped = glib.markupEscapeText(text.ptr, @intCast(text.len));
        defer glib.free(escaped);

        var buf: [1024]u8 = undefined;
        const markup: [:0]const u8 = std.fmt.bufPrintSentinel(
            &buf,
            "<span foreground=\"#{x:0>2}{x:0>2}{x:0>2}\" weight=\"{s}\">{s}</span>",
            .{
                foreground.r,
                foreground.g,
                foreground.b,
                if (bold) "bold" else "normal",
                std.mem.span(escaped),
            },
            0,
        ) catch markup: {
            // The title is too long for the buffer. Show it without color.
            break :markup "";
        };

        if (priv.label) |label| {
            if (markup.len > 0) label.setMarkup(markup) else label.setText(text);
        }
        self.as(gtk.Widget).queueDraw();
    }

    fn snapshot(self: *Self, snap: *gtk.Snapshot) callconv(.c) void {
        const priv = self.private();
        const widget = self.as(gtk.Widget);
        const rect: graphene.Rect = .{
            .f_origin = .{ .f_x = 0, .f_y = 0 },
            .f_size = .{
                .f_width = @floatFromInt(widget.getWidth()),
                .f_height = @floatFromInt(widget.getHeight()),
            },
        };
        snap.appendColor(&priv.background, &rect);
        if (priv.label) |label| widget.snapshotChild(label.as(gtk.Widget), snap);
    }

    fn dispose(self: *Self) callconv(.c) void {
        const priv = self.private();
        if (priv.label) |label| {
            label.as(gtk.Widget).unparent();
            priv.label = null;
        }

        gobject.Object.virtual_methods.dispose.call(
            Class.parent,
            self.as(Parent),
        );
    }

    const C = Common(Self, Private);
    pub const as = C.as;
    pub const ref = C.ref;
    pub const unref = C.unref;
    const private = C.private;

    pub const Class = extern struct {
        parent_class: Parent.Class,
        var parent: *Parent.Class = undefined;
        pub const Instance = Self;

        fn init(class: *Class) callconv(.c) void {
            gtk.Widget.Class.setCssName(class.as(gtk.Widget.Class), "ghostty-tile-title-bar");
            gtk.Widget.virtual_methods.snapshot.implement(class, &snapshot);
            gobject.Object.virtual_methods.dispose.implement(class, &dispose);
        }

        pub const as = C.Class.as;
    };
};

test "accent color has contrast" {
    const testing = std.testing;
    var config = try configpkg.Config.default(testing.allocator);
    defer config.deinit();
    const colors = Colors.fromConfig(&config);
    try testing.expect(contrast(colors.accent, colors.background) >= 3.0);
}

test "mix" {
    const testing = std.testing;
    const a: configpkg.Config.Color = .{ .r = 0, .g = 0, .b = 0 };
    const b: configpkg.Config.Color = .{ .r = 200, .g = 100, .b = 50 };
    const m = mix(a, b, 0.5);
    try testing.expectEqual(@as(u8, 100), m.r);
    try testing.expectEqual(@as(u8, 50), m.g);
    try testing.expectEqual(@as(u8, 25), m.b);
}
