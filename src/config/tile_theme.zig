//! BooTTY: Tile themes.
//!
//! A tile theme gives one surface (a tile: a window, tab or split) its own
//! colors. Other surfaces keep their colors. The tile theme is applied on
//! top of the normal configuration of the surface, so a configuration
//! reload keeps the tile theme.
//!
//! Only the color keys of the theme file are used. All other keys in a
//! theme file (for example fonts) are ignored, so that a tile theme cannot
//! change the layout of a tile.
const std = @import("std");
const Allocator = std.mem.Allocator;

const global = @import("../global.zig");
const cli = @import("../cli.zig");
const Config = @import("Config.zig");
const themepkg = @import("theme.zig");

const log = std.log.scoped(.tile_theme);

/// The configuration keys that a tile theme changes.
pub const color_keys = [_][]const u8{
    "palette",
    "background",
    "foreground",
    "cursor-color",
    "cursor-text",
    "selection-foreground",
    "selection-background",
    "bold-color",
};

pub const ApplyError = Allocator.Error || error{ThemeNotFound} || anyerror;

/// Return a copy of `base` that has the colors of the theme `name`.
/// The caller owns the returned configuration.
pub fn apply(
    alloc_gpa: Allocator,
    base: *const Config,
    name: []const u8,
) ApplyError!Config {
    var result = try base.clone(alloc_gpa);
    errdefer result.deinit();

    var theme = try loadThemeFile(alloc_gpa, name);
    defer theme.deinit();

    copyColors(&result, &theme);
    return result;
}

/// Copy the tile theme color keys from `src` to `dst`. The color types are
/// plain values, so no allocation is necessary.
pub fn copyColors(dst: *Config, src: *const Config) void {
    inline for (color_keys) |key| {
        @field(dst, key) = @field(src, key);
    }
}

/// Load only the theme file `name` into a default configuration.
fn loadThemeFile(alloc_gpa: Allocator, name: []const u8) ApplyError!Config {
    var theme = try Config.default(alloc_gpa);
    errdefer theme.deinit();

    const arena = theme._arena.?.allocator();
    const themefile = (try themepkg.open(
        arena,
        name,
        &theme._diagnostics,
    )) orelse {
        log.warn("tile theme not found name={s}", .{name});
        return error.ThemeNotFound;
    };
    defer themefile.file.close(global.io());

    var buf: [2048]u8 = undefined;
    var file_reader = themefile.file.reader(global.io(), &buf);
    var iter: cli.args.LineIterator = .{
        .r = &file_reader.interface,
        .filepath = themefile.path,
    };
    try theme.loadIter(alloc_gpa, &iter);
    return theme;
}

/// A list of theme names. All memory is in the arena.
pub const List = struct {
    arena: std.heap.ArenaAllocator,
    names: []const []const u8,

    pub fn deinit(self: *List) void {
        self.arena.deinit();
    }

    /// Return the index of `name` in the list, or null.
    pub fn indexOf(self: *const List, name: []const u8) ?usize {
        for (self.names, 0..) |n, i| {
            if (std.mem.eql(u8, n, name)) return i;
        }
        return null;
    }
};

/// Return the themes for a tile: the `tile-theme-cycle` list if it is not
/// empty, else all available themes.
pub fn cycleList(alloc_gpa: Allocator, cycle: []const [:0]const u8) Allocator.Error!List {
    if (cycle.len == 0) return try listAll(alloc_gpa);

    var arena = std.heap.ArenaAllocator.init(alloc_gpa);
    errdefer arena.deinit();
    const alloc = arena.allocator();
    const names = try alloc.alloc([]const u8, cycle.len);
    for (cycle, 0..) |n, i| names[i] = try alloc.dupe(u8, n);
    return .{ .arena = arena, .names = names };
}

/// Return the names of all available themes, sorted and without
/// duplicates. A theme in the user theme directory hides a theme with the
/// same name in the resources directory.
pub fn listAll(alloc_gpa: Allocator) Allocator.Error!List {
    var arena = std.heap.ArenaAllocator.init(alloc_gpa);
    errdefer arena.deinit();
    const alloc = arena.allocator();

    var names: std.ArrayList([]const u8) = .empty;
    var it: themepkg.LocationIterator = .{ .arena_alloc = alloc };
    while (it.next() catch null) |loc| {
        var dir = std.Io.Dir.cwd().openDir(
            global.io(),
            loc.dir,
            .{ .iterate = true },
        ) catch continue;
        defer dir.close(global.io());

        var walker = dir.iterate();
        while (walker.next(global.io()) catch null) |entry| {
            switch (entry.kind) {
                .file, .sym_link => {},
                else => continue,
            }
            if (entry.name.len == 0 or entry.name[0] == '.') continue;
            try names.append(alloc, try alloc.dupe(u8, entry.name));
        }
    }

    std.mem.sortUnstable([]const u8, names.items, {}, struct {
        fn lessThan(_: void, a: []const u8, b: []const u8) bool {
            return std.ascii.orderIgnoreCase(a, b) == .lt;
        }
    }.lessThan);

    // Remove duplicates (the same theme in more than one location).
    var out: usize = 0;
    for (names.items) |n| {
        if (out > 0 and std.mem.eql(u8, names.items[out - 1], n)) continue;
        names.items[out] = n;
        out += 1;
    }

    return .{ .arena = arena, .names = names.items[0..out] };
}

/// The direction for `pick`.
pub const Direction = enum { next, previous, random };

/// Pick a theme from `list`. `current` is the theme that the tile has now,
/// if any. Returns null if the list is empty.
pub fn pick(
    list: *const List,
    current: ?[]const u8,
    direction: Direction,
) ?[]const u8 {
    const len = list.names.len;
    if (len == 0) return null;

    const idx: ?usize = if (current) |c| list.indexOf(c) else null;
    return list.names[
        switch (direction) {
            .next => if (idx) |i| (i + 1) % len else 0,
            .previous => if (idx) |i| (i + len - 1) % len else len - 1,
            .random => random: {
                var rand_buf: [8]u8 = undefined;
                global.io().random(&rand_buf);
                const r = std.mem.readInt(u64, &rand_buf, .little);
                var i: usize = @intCast(r % len);
                // Do not pick the same theme again if there is a choice.
                if (len > 1 and idx != null and i == idx.?) i = (i + 1) % len;
                break :random i;
            },
        }
    ];
}

test "pick next and previous" {
    const testing = std.testing;
    var list: List = .{
        .arena = .init(testing.allocator),
        .names = &.{ "a", "b", "c" },
    };
    defer list.deinit();

    try testing.expectEqualStrings("a", pick(&list, null, .next).?);
    try testing.expectEqualStrings("c", pick(&list, null, .previous).?);
    try testing.expectEqualStrings("b", pick(&list, "a", .next).?);
    try testing.expectEqualStrings("a", pick(&list, "c", .next).?);
    try testing.expectEqualStrings("c", pick(&list, "a", .previous).?);
    try testing.expectEqualStrings("a", pick(&list, "unknown", .next).?);

    const r = pick(&list, "b", .random).?;
    try testing.expect(!std.mem.eql(u8, r, "b"));
}

test "pick from empty list" {
    const testing = std.testing;
    var list: List = .{ .arena = .init(testing.allocator), .names = &.{} };
    defer list.deinit();
    try testing.expect(pick(&list, null, .next) == null);
}

test "copyColors changes only colors" {
    const testing = std.testing;
    var base = try Config.default(testing.allocator);
    defer base.deinit();
    base.@"font-size" = 20;

    var theme = try Config.default(testing.allocator);
    defer theme.deinit();
    theme.background = .{ .r = 1, .g = 2, .b = 3 };
    theme.@"font-size" = 8;

    copyColors(&base, &theme);
    try testing.expectEqual(@as(u8, 1), base.background.r);
    try testing.expectEqual(@as(f32, 20), base.@"font-size");
}

/// The decoration colors of a tile: the colors of its border and title
/// bar. The GTK apprt (src/apprt/gtk/class/tile_frame.zig) and the macOS
/// app (through `ghostty_surface_tile_colors`) both use it, so that the
/// tiles look the same on all platforms.
pub const Colors = struct {
    background: Config.Color,
    foreground: Config.Color,
    accent: Config.Color,

    /// Calculate the tile colors from a configuration. The accent color is
    /// the most saturated color of the normal and bright palette colors
    /// that has good contrast with the background. If no palette color
    /// has good contrast, the accent is the foreground color.
    pub fn fromConfig(config: *const Config) Colors {
        const bg = config.background;
        const fg = config.foreground;

        var best: ?Config.Color = null;
        var best_score: f64 = 0;
        const candidates = [_]u8{ 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14 };
        for (candidates) |i| {
            const rgb = config.palette.value[i];
            const c: Config.Color = .{ .r = rgb.r, .g = rgb.g, .b = rgb.b };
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

fn luminance(c: Config.Color) f64 {
    return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);
}

/// WCAG contrast ratio of two colors (1 to 21).
fn contrast(a: Config.Color, b: Config.Color) f64 {
    const la = luminance(a);
    const lb = luminance(b);
    return (@max(la, lb) + 0.05) / (@min(la, lb) + 0.05);
}

/// HSV saturation of a color (0 to 1).
fn saturation(c: Config.Color) f64 {
    const max: f64 = @floatFromInt(@max(c.r, @max(c.g, c.b)));
    const min: f64 = @floatFromInt(@min(c.r, @min(c.g, c.b)));
    if (max == 0) return 0;
    return (max - min) / max;
}

test "tile colors: accent color has contrast" {
    const testing = std.testing;
    var config = try Config.default(testing.allocator);
    defer config.deinit();
    const colors = Colors.fromConfig(&config);
    try testing.expect(contrast(colors.accent, colors.background) >= 3.0);
}

test "tile colors: accent is the foreground without a good palette color" {
    const testing = std.testing;
    var config = try Config.default(testing.allocator);
    defer config.deinit();

    // All palette colors are the same as the background: no contrast.
    config.background = .{ .r = 10, .g = 10, .b = 10 };
    config.foreground = .{ .r = 240, .g = 240, .b = 240 };
    for (&config.palette.value) |*c| c.* = .{ .r = 10, .g = 10, .b = 10 };

    const colors = Colors.fromConfig(&config);
    try testing.expectEqual(config.foreground, colors.accent);
}
