import AppKit
import GhosttyKit

/// bootty: A popover to choose the tile theme of one surface.
///
/// When the selection changes, the surface shows a preview of the theme.
/// Enter (or a click on a row) keeps the theme. Escape (or a click outside
/// the popover) restores the theme that the surface had before.
///
/// This is a popover and not a sheet, because a sheet dims the window, and
/// then the live preview is hard to see.
///
/// Reference: src/apprt/gtk/class/tile_theme_dialog.zig
final class TileThemePicker: NSViewController {
    /// The list entry that removes the tile theme.
    static let noneLabel = "(Configured colors)"

    /// The picker that is open now. Only one picker is open at a time. This
    /// reference also keeps the picker alive while it is on the screen.
    private static var current: TileThemePicker?

    /// Open a picker for `surfaceView`, anchored near its top right corner.
    static func show(for surfaceView: Ghostty.SurfaceView) {
        current?.popover.close()

        let picker = TileThemePicker(surfaceView: surfaceView)
        current = picker
        picker.present()
    }

    private weak var surfaceView: Ghostty.SurfaceView?

    /// The tile theme of the surface when the picker opened, or nil.
    private let original: String?

    /// The tile theme that the picker applied last. Nil means the
    /// configured colors.
    private var applied: String?

    /// True when the user confirmed a theme. If false when the picker
    /// closes, the original theme is restored.
    private var committed = false

    /// All entries. The first entry removes the tile theme.
    private let allNames: [String]

    /// The entries that match the search text.
    private var names: [String]

    private let popover = NSPopover()
    private let searchField = NSSearchField()
    private let tableView = TileThemeTableView()

    private init(surfaceView: Ghostty.SurfaceView) {
        self.surfaceView = surfaceView

        var original: String?
        if let surface = surfaceView.surface {
            let name = Ghostty.AllocatedString(ghostty_surface_tile_theme(surface)).string
            original = name.isEmpty ? nil : name
        }
        self.original = original
        self.applied = original

        let list = Ghostty.AllocatedString(ghostty_tile_theme_list()).string
        let themes = list.split(separator: "\n").map(String.init)
        self.allNames = [Self.noneLabel] + themes
        self.names = allNames

        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not supported")
    }

    // MARK: - View

    override func loadView() {
        searchField.placeholderString = "Search themes…"
        searchField.delegate = self
        searchField.translatesAutoresizingMaskIntoConstraints = false

        let column = NSTableColumn(identifier: .init("name"))
        column.resizingMask = .autoresizingMask
        tableView.addTableColumn(column)
        tableView.headerView = nil
        tableView.style = .sourceList
        tableView.rowHeight = 22
        tableView.allowsEmptySelection = false
        tableView.focusRingType = .none
        tableView.dataSource = self
        tableView.delegate = self
        // A click selects a row, which shows a preview. A double-click
        // keeps the theme.
        tableView.target = self
        tableView.doubleAction = #selector(rowDoubleClicked(_:))
        tableView.onCommit = { [weak self] in self?.commit() }
        tableView.onCancel = { [weak self] in self?.popover.close() }

        let scrollView = NSScrollView()
        scrollView.documentView = tableView
        scrollView.hasVerticalScroller = true
        scrollView.hasHorizontalScroller = false
        scrollView.drawsBackground = false
        scrollView.translatesAutoresizingMaskIntoConstraints = false

        let root = NSView()
        root.addSubview(searchField)
        root.addSubview(scrollView)
        NSLayoutConstraint.activate([
            root.widthAnchor.constraint(equalToConstant: 320),
            searchField.topAnchor.constraint(equalTo: root.topAnchor, constant: 10),
            searchField.leadingAnchor.constraint(equalTo: root.leadingAnchor, constant: 10),
            searchField.trailingAnchor.constraint(equalTo: root.trailingAnchor, constant: -10),
            scrollView.topAnchor.constraint(equalTo: searchField.bottomAnchor, constant: 6),
            scrollView.leadingAnchor.constraint(equalTo: root.leadingAnchor, constant: 4),
            scrollView.trailingAnchor.constraint(equalTo: root.trailingAnchor, constant: -4),
            scrollView.bottomAnchor.constraint(equalTo: root.bottomAnchor, constant: -6),
            scrollView.heightAnchor.constraint(equalToConstant: 360),
        ])
        view = root
    }

    private func present() {
        guard let surfaceView else { return }

        popover.contentViewController = self
        // Transient: a click outside the popover closes it. A popover does
        // not dim the window, so the preview is easy to see.
        popover.behavior = .transient
        popover.animates = false
        popover.delegate = self

        // Point at a spot near the top right corner, below the top edge.
        // Most of the tile stays visible for the preview.
        let bounds = surfaceView.bounds
        let x = max(bounds.width - 180, 0)
        let y = surfaceView.isFlipped ? 4 : bounds.height - 4
        let rect = NSRect(x: x, y: y, width: 1, height: 1)
        let edge: NSRectEdge = surfaceView.isFlipped ? .maxY : .minY
        popover.show(relativeTo: rect, of: surfaceView, preferredEdge: edge)

        // Select the current theme. This does not change the theme, because
        // it is the theme that the surface has now.
        selectName(original ?? Self.noneLabel)

        // Give the focus to the search field now and again on later passes
        // of the main queue. Other code (for example the command palette
        // when it closes) can move the focus back to the terminal.
        focusSearchField()
        DispatchQueue.main.async { [weak self] in self?.focusSearchField() }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) { [weak self] in
            self?.focusSearchField()
        }

        // AppKit makes a popover the key window only after a click in it.
        // Until then the terminal window gets the keys, so catch them here.
        installKeyMonitor()
    }

    /// Make the search field the first responder of the popover and ask
    /// for the popover to become the key window. Note: a popover window
    /// reports the key state of its parent in `isKeyWindow`, so compare
    /// with `NSApp.keyWindow` to know which window gets the keys.
    private func focusSearchField() {
        guard popover.isShown, let window = view.window else { return }
        window.makeKey()
        if searchField.currentEditor() == nil {
            window.makeFirstResponder(searchField)
        }
    }

    /// The text editor of the search field. Make the search field the first
    /// responder of the popover only if it is not already, because that
    /// selects all of its text.
    private var searchEditor: NSText? {
        if let editor = searchField.currentEditor() { return editor }
        view.window?.makeFirstResponder(searchField)
        return searchField.currentEditor()
    }

    // MARK: - Key monitor

    private var keyMonitor: Any?

    /// While the picker is open, key presses that go to a different window
    /// of this app are sent to the picker. Without this, the terminal gets
    /// the keys when macOS does not make the popover the key window.
    private func installKeyMonitor() {
        removeKeyMonitor()
        keyMonitor = NSEvent.addLocalMonitorForEvents(matching: [.keyDown]) { [weak self] event in
            guard let self else { return event }
            return self.handleMonitoredKey(event)
        }
    }

    private func removeKeyMonitor() {
        if let keyMonitor { NSEvent.removeMonitor(keyMonitor) }
        keyMonitor = nil
    }

    private func handleMonitoredKey(_ event: NSEvent) -> NSEvent? {
        guard popover.isShown, let popoverWindow = view.window else { return event }

        // The popover has the keys: normal handling.
        if event.window === popoverWindow { return event }

        // Shortcuts with Command: the edit shortcuts act on the search field,
        // so that for example Cmd+V does not paste into the terminal. Other
        // shortcuts (for example Cmd+Q) are unchanged.
        if event.modifierFlags.contains(.command) {
            let others: NSEvent.ModifierFlags = [.shift, .control, .option]
            guard event.modifierFlags.isDisjoint(with: others),
                  let key = event.charactersIgnoringModifiers?.lowercased()
            else { return event }
            switch key {
            case "a": searchEditor?.selectAll(nil)
            case "c": searchEditor?.copy(nil)
            case "v": searchEditor?.paste(nil)
            case "x": searchEditor?.cut(nil)
            default: return event
            }
            return nil
        }

        switch event.keyCode {
        case 126: moveSelection(-1)                  // Up
        case 125: moveSelection(1)                   // Down
        case 116: moveSelection(-10)                 // Page Up
        case 121: moveSelection(10)                  // Page Down
        case 36, 76: commit()                        // Return, keypad Enter
        case 53: popover.close()                     // Escape
        default:
            // Other keys (letters, Backspace, Left, Right): type into the
            // search field.
            searchEditor?.keyDown(with: event)
        }
        return nil
    }

    // MARK: - Selection

    private var selectedName: String? {
        let row = tableView.selectedRow
        guard row >= 0, row < names.count else { return nil }
        return names[row]
    }

    /// Select the row of `name` and scroll to it. If `name` is not in the
    /// list, select the first row.
    private func selectName(_ name: String) {
        let row = names.firstIndex(of: name) ?? 0
        selectRow(row)
    }

    private func selectRow(_ row: Int) {
        guard !names.isEmpty else { return }
        let row = min(max(row, 0), names.count - 1)
        tableView.selectRowIndexes(IndexSet(integer: row), byExtendingSelection: false)
        tableView.scrollRowToVisible(row)
    }

    private func moveSelection(_ delta: Int) {
        guard !names.isEmpty else { return }
        let current = tableView.selectedRow
        selectRow(current < 0 ? 0 : current + delta)
    }

    /// Apply the selected entry to the surface, as a preview.
    private func applySelected() {
        guard let name = selectedName else { return }
        applyTheme(name == Self.noneLabel ? nil : name)
    }

    private func applyTheme(_ name: String?) {
        guard name != applied else { return }
        guard let surface = surfaceView?.surface else { return }
        let value = name ?? ""
        let ok = value.withCString { ptr in
            ghostty_surface_set_tile_theme(surface, ptr, UInt(value.utf8.count))
        }
        if ok { applied = name }
    }

    private func commit() {
        applySelected()
        committed = true
        popover.close()
    }

    @objc private func rowDoubleClicked(_ sender: Any?) {
        // A click on empty space below the last row has no row.
        guard tableView.clickedRow >= 0 else { return }
        commit()
    }

    /// Show only the entries that contain the search text. Keep the
    /// selected entry if it is still in the list.
    private func filter() {
        let previous = selectedName
        let query = searchField.stringValue.trimmingCharacters(in: .whitespaces)
        names = query.isEmpty
            ? allNames
            : allNames.filter { $0.localizedCaseInsensitiveContains(query) }
        tableView.reloadData()
        if let previous {
            selectName(previous)
        } else {
            selectRow(0)
        }
    }
}

// MARK: - NSPopoverDelegate

extension TileThemePicker: NSPopoverDelegate {
    func popoverDidShow(_ notification: Notification) {
        focusSearchField()
    }

    func popoverDidClose(_ notification: Notification) {
        removeKeyMonitor()
        if !committed { applyTheme(original) }

        if let surfaceView {
            Ghostty.moveFocus(to: surfaceView)
        }

        if Self.current === self { Self.current = nil }
    }
}

// MARK: - NSSearchFieldDelegate

extension TileThemePicker: NSSearchFieldDelegate {
    func controlTextDidChange(_ obj: Notification) {
        filter()
    }

    func control(
        _ control: NSControl,
        textView: NSTextView,
        doCommandBy commandSelector: Selector
    ) -> Bool {
        switch commandSelector {
        case #selector(NSResponder.moveUp(_:)):
            moveSelection(-1)
        case #selector(NSResponder.moveDown(_:)):
            moveSelection(1)
        case #selector(NSResponder.scrollPageUp(_:)),
             #selector(NSResponder.pageUp(_:)):
            moveSelection(-10)
        case #selector(NSResponder.scrollPageDown(_:)),
             #selector(NSResponder.pageDown(_:)):
            moveSelection(10)
        case #selector(NSResponder.insertNewline(_:)):
            commit()
        case #selector(NSResponder.cancelOperation(_:)):
            // Escape: close without commit. popoverDidClose restores the
            // original theme.
            popover.close()
        default:
            return false
        }
        return true
    }
}

// MARK: - NSTableViewDataSource, NSTableViewDelegate

extension TileThemePicker: NSTableViewDataSource, NSTableViewDelegate {
    func numberOfRows(in tableView: NSTableView) -> Int {
        names.count
    }

    func tableView(
        _ tableView: NSTableView,
        viewFor tableColumn: NSTableColumn?,
        row: Int
    ) -> NSView? {
        let id = NSUserInterfaceItemIdentifier("TileThemeCell")
        let cell: NSTableCellView
        if let reused = tableView.makeView(withIdentifier: id, owner: nil) as? NSTableCellView {
            cell = reused
        } else {
            cell = NSTableCellView()
            cell.identifier = id
            let text = NSTextField(labelWithString: "")
            text.lineBreakMode = .byTruncatingTail
            text.translatesAutoresizingMaskIntoConstraints = false
            cell.addSubview(text)
            cell.textField = text
            NSLayoutConstraint.activate([
                text.leadingAnchor.constraint(equalTo: cell.leadingAnchor, constant: 6),
                text.trailingAnchor.constraint(equalTo: cell.trailingAnchor, constant: -6),
                text.centerYAnchor.constraint(equalTo: cell.centerYAnchor),
            ])
        }
        cell.textField?.stringValue = names[row]
        return cell
    }

    func tableViewSelectionDidChange(_ notification: Notification) {
        applySelected()
    }
}

/// The theme list. When the list has the keyboard focus, Enter keeps the
/// selected theme and Escape restores the original theme. The arrow keys
/// use the normal table behavior, which changes the selection.
final class TileThemeTableView: NSTableView {
    var onCommit: (() -> Void)?
    var onCancel: (() -> Void)?

    override func keyDown(with event: NSEvent) {
        switch event.keyCode {
        case 36, 76: // Return, keypad Enter
            onCommit?()
        case 53: // Escape
            onCancel?()
        default:
            super.keyDown(with: event)
        }
    }
}

extension Ghostty.SurfaceView {
    /// bootty: Show the tile theme picker for this surface.
    func promptTileTheme() {
        TileThemePicker.show(for: self)
    }
}
