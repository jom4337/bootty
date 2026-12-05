//! BooTTY: A popover to choose the tile theme of one surface. When the
//! selection changes, the surface shows a preview of the theme. Enter (or a
//! click) keeps the theme. Escape (or a click outside the popover) restores
//! the theme that the surface had before.
//!
//! This is a popover and not a modal dialog, because a modal dialog dims the
//! window, and then the live preview is hard to see.
const std = @import("std");
const gdk = @import("gdk");
const gio = @import("gio");
const glib = @import("glib");
const gobject = @import("gobject");
const gtk = @import("gtk");

const configpkg = @import("../../../config.zig");
const gresource = @import("../build/gresource.zig");
const i18n = @import("../../../os/main.zig").i18n;
const ext = @import("../ext.zig");
const Common = @import("../class.zig").Common;
const WeakRef = @import("../weak_ref.zig").WeakRef;
const Application = @import("application.zig").Application;
const Surface = @import("surface.zig").Surface;

const log = std.log.scoped(.gtk_ghostty_tile_theme_dialog);

pub const TileThemeDialog = extern struct {
    const Self = @This();
    parent_instance: Parent,
    pub const Parent = gtk.Popover;
    pub const getGObjectType = gobject.ext.defineClass(Self, .{
        .name = "GhosttyTileThemeDialog",
        .instanceInit = &init,
        .classInit = &Class.init,
        .parent_class = &Class.parent,
        .private = .{ .Type = Private, .offset = &Private.offset },
    });

    /// The list entry that removes the tile theme.
    const none_label = "(Configured colors)";

    const Private = struct {
        /// The surface that gets the theme.
        surface: WeakRef(Surface) = .empty,

        /// The tile theme of the surface when the dialog opened.
        original: ?[:0]const u8 = null,

        /// True when the user confirmed a theme. If false when the dialog
        /// closes, the original theme is restored.
        committed: bool = false,

        // Template bindings
        search: *gtk.SearchEntry,
        view: *gtk.ListView,
        model: *gtk.SingleSelection,
        source: *gtk.StringList,

        pub var offset: c_int = 0;
    };

    fn init(self: *Self, _: *Class) callconv(.c) void {
        gtk.Widget.initTemplate(self.as(gtk.Widget));
    }

    /// Create a dialog for `surface`. Show it with `present`.
    pub fn new(surface: *Surface) *Self {
        const self = gobject.ext.newInstance(Self, .{});
        const priv = self.private();
        priv.surface.set(surface);

        const alloc = Application.default().allocator();
        if (surface.core()) |core| {
            if (core.getTileTheme()) |v| {
                priv.original = alloc.dupeSentinel(u8, v, 0) catch null;
            }
        }

        // Fill the list. The first entry removes the tile theme.
        priv.source.append(none_label);
        var list = configpkg.tile_theme.listAll(alloc) catch |err| {
            log.warn("unable to list themes err={}", .{err});
            return self;
        };
        defer list.deinit();
        log.debug("tile theme picker found themes count={}", .{list.names.len});

        var select: c_uint = 0;
        var buf: [256]u8 = undefined;
        for (list.names, 0..) |name, i| {
            const z = std.fmt.bufPrintSentinel(&buf, "{s}", .{name}, 0) catch continue;
            priv.source.append(z);
            if (priv.original) |orig| {
                if (std.mem.eql(u8, orig, name)) select = @intCast(i + 1);
            }
        }

        // Select the current theme. The preview does nothing because the
        // theme does not change.
        priv.model.setSelected(select);
        return self;
    }

    /// Show the popover at the top right of the surface. The popover
    /// becomes a child of the surface until it closes.
    pub fn present(self: *Self) void {
        const priv = self.private();
        const surface = priv.surface.get() orelse return;
        defer surface.unref();

        const widget = self.as(gtk.Widget);
        const surface_widget = surface.as(gtk.Widget);
        widget.setParent(surface_widget);

        // Point at a spot near the top right corner. The popover is 320
        // pixels wide and is centered on this spot, so most of the tile
        // stays visible for the preview.
        const width = surface_widget.getWidth();
        const rect: gdk.Rectangle = .{
            .f_x = @max(width - 180, 0),
            .f_y = 4,
            .f_width = 1,
            .f_height = 1,
        };
        const popover = self.as(gtk.Popover);
        popover.setPointingTo(&rect);

        // The surface must look focused while the popover has the focus.
        surface.setTileThemePicking(true);
        popover.popup();
        log.debug("tile theme picker opened visible={} source={} visible_rows={}", .{
            widget.getVisible() != 0,
            priv.source.as(gio.ListModel).getNItems(),
            priv.model.as(gio.ListModel).getNItems(),
        });
        _ = priv.search.as(gtk.Widget).grabFocus();
    }

    /// Scroll to the selected theme when the popover is on the screen.
    /// The list must have its size first, so this cannot happen in
    /// `present`.
    fn mapped(_: *gtk.Popover, self: *Self) callconv(.c) void {
        _ = glib.idleAdd(scrollIdle, self.ref());
    }

    fn scrollIdle(ud: ?*anyopaque) callconv(.c) c_int {
        const self: *Self = @ptrCast(@alignCast(ud orelse return 0));
        defer self.unref();
        const priv = self.private();
        const pos = priv.model.getSelected();
        if (pos != gtk.INVALID_LIST_POSITION) {
            priv.view.scrollTo(pos, .{ .focus = true, .select = true }, null);
        }
        _ = priv.search.as(gtk.Widget).grabFocus();
        return 0;
    }

    /// Apply the selected theme to the surface.
    fn applySelected(self: *Self) void {
        const priv = self.private();
        const item = priv.model.getSelectedItem() orelse return;
        const str_obj = gobject.ext.cast(gtk.StringObject, item) orelse return;
        const name = std.mem.span(str_obj.getString());
        self.applyTheme(if (std.mem.eql(u8, name, none_label)) null else name);
    }

    fn applyTheme(self: *Self, name: ?[]const u8) void {
        const priv = self.private();
        const surface = priv.surface.get() orelse return;
        defer surface.unref();
        const core = surface.core() orelse return;
        core.setTileTheme(name) catch |err| {
            log.warn("unable to set tile theme err={}", .{err});
        };
    }

    fn commit(self: *Self) void {
        const priv = self.private();
        self.applySelected();
        priv.committed = true;
        self.as(gtk.Popover).popdown();
    }

    fn moveSelection(self: *Self, delta: i32) void {
        const priv = self.private();
        const n = priv.model.as(gio.ListModel).getNItems();
        if (n == 0) return;
        const cur = priv.model.getSelected();
        const cur_i: i64 = if (cur == gtk.INVALID_LIST_POSITION) -1 else @intCast(cur);
        const next: i64 = std.math.clamp(cur_i + delta, 0, @as(i64, @intCast(n)) - 1);
        const pos: c_uint = @intCast(next);
        priv.model.setSelected(pos);
        priv.view.scrollTo(pos, .{}, null);
    }

    //---------------------------------------------------------------
    // Signal handlers

    fn selectedChanged(
        _: *gtk.SingleSelection,
        _: *gobject.ParamSpec,
        self: *Self,
    ) callconv(.c) void {
        self.applySelected();
    }

    fn searchActivated(_: *gtk.SearchEntry, self: *Self) callconv(.c) void {
        self.commit();
    }

    fn rowActivated(_: *gtk.ListView, pos: c_uint, self: *Self) callconv(.c) void {
        self.private().model.setSelected(pos);
        self.commit();
    }

    fn searchStopped(_: *gtk.SearchEntry, self: *Self) callconv(.c) void {
        // Escape: close without commit. `closed` restores the theme.
        self.as(gtk.Popover).popdown();
    }

    fn searchKeyPressed(
        _: *gtk.EventControllerKey,
        keyval: c_uint,
        _: c_uint,
        _: gdk.ModifierType,
        self: *Self,
    ) callconv(.c) c_int {
        switch (keyval) {
            gdk.KEY_Up, gdk.KEY_KP_Up => self.moveSelection(-1),
            gdk.KEY_Down, gdk.KEY_KP_Down => self.moveSelection(1),
            gdk.KEY_Page_Up, gdk.KEY_KP_Page_Up => self.moveSelection(-10),
            gdk.KEY_Page_Down, gdk.KEY_KP_Page_Down => self.moveSelection(10),
            else => return 0,
        }
        return 1;
    }

    fn closed(_: *gtk.Popover, self: *Self) callconv(.c) void {
        const priv = self.private();
        log.debug("tile theme picker closed committed={}", .{priv.committed});
        if (!priv.committed) self.applyTheme(priv.original);

        if (priv.surface.get()) |surface| {
            defer surface.unref();
            surface.setTileThemePicking(false);
            _ = surface.as(gtk.Widget).grabFocus();
        }

        // Remove the popover from the surface. GTK does not allow this
        // inside the `closed` signal, so do it when GTK is idle. The
        // reference keeps the popover alive until then.
        _ = self.ref();
        _ = glib.idleAdd(unparentIdle, self);
    }

    fn unparentIdle(ud: ?*anyopaque) callconv(.c) c_int {
        const self: *Self = @ptrCast(@alignCast(ud orelse return 0));
        self.as(gtk.Widget).unparent();
        self.unref();
        return 0;
    }

    //---------------------------------------------------------------
    // Virtual methods

    fn dispose(self: *Self) callconv(.c) void {
        self.private().surface.set(null);

        gtk.Widget.disposeTemplate(
            self.as(gtk.Widget),
            getGObjectType(),
        );

        gobject.Object.virtual_methods.dispose.call(
            Class.parent,
            self.as(Parent),
        );
    }

    fn finalize(self: *Self) callconv(.c) void {
        const priv = self.private();
        if (priv.original) |v| {
            Application.default().allocator().free(v);
            priv.original = null;
        }

        gobject.Object.virtual_methods.finalize.call(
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
            gtk.Widget.Class.setTemplateFromResource(
                class.as(gtk.Widget.Class),
                comptime gresource.blueprint(.{
                    .major = 1,
                    .minor = 5,
                    .name = "tile-theme-dialog",
                }),
            );

            // Bindings
            class.bindTemplateChildPrivate("search", .{});
            class.bindTemplateChildPrivate("view", .{});
            class.bindTemplateChildPrivate("model", .{});
            class.bindTemplateChildPrivate("source", .{});

            // Template callbacks
            class.bindTemplateCallback("closed", &closed);
            class.bindTemplateCallback("mapped", &mapped);
            class.bindTemplateCallback("search_stopped", &searchStopped);
            class.bindTemplateCallback("search_activated", &searchActivated);
            class.bindTemplateCallback("search_key_pressed", &searchKeyPressed);
            class.bindTemplateCallback("row_activated", &rowActivated);
            class.bindTemplateCallback("selected_changed", &selectedChanged);

            // Virtual methods
            gobject.Object.virtual_methods.dispose.implement(class, &dispose);
            gobject.Object.virtual_methods.finalize.implement(class, &finalize);
        }

        pub const as = C.Class.as;
        pub const bindTemplateChildPrivate = C.Class.bindTemplateChildPrivate;
        pub const bindTemplateCallback = C.Class.bindTemplateCallback;
    };
};
