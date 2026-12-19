"""Folder views: an icon grid and a details list over the same entries."""
import os, time
from pathlib import Path
from typing import NamedTuple
from PySide6.QtCore import QMimeData, QSize, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QListView, QListWidget,
                               QListWidgetItem, QMenu, QStackedWidget, QTreeWidget,
                               QTreeWidgetItem)
from . import core, icons


class Entry(NamedTuple):
    path: Path
    is_dir: bool
    size: int
    mtime: float


class Cell(QListWidgetItem):
    """Grid item. Holds its Entry as a Python attribute."""


class Row(QTreeWidgetItem):
    """List row that sorts folders first, then by the clicked column."""
    def __lt__(self, other):
        tree = self.treeWidget()
        a, b = self.entry, other.entry
        if a.is_dir != b.is_dir:
            return a.is_dir == (tree.header().sortIndicatorOrder() == Qt.AscendingOrder)
        key = (lambda e: e.path.name.lower(), lambda e: e.size, lambda e: e.mtime)
        return key[tree.sortColumn()](a) < key[tree.sortColumn()](b)


class Draggable:
    """Drag files out as URLs. Dropped URLs go out through the dropped signal."""
    def mimeData(self, items):
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(str(i.entry.path)) for i in items])
        return data

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    dragMoveEvent = dragEnterEvent

    def dropEvent(self, e):
        paths = [Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        item = self.itemAt(e.position().toPoint())
        target = item.entry.path if item is not None and item.entry.is_dir else None
        if paths:
            self.dropped.emit(paths, target, bool(e.modifiers() & Qt.ControlModifier))
        e.acceptProposedAction()


class DragList(Draggable, QListWidget):
    dropped = Signal(list, object, bool)


class DragTree(Draggable, QTreeWidget):
    dropped = Signal(list, object, bool)


class FolderPage(QStackedWidget):
    opened = Signal(object)
    selection = Signal()
    dropped = Signal(list, object, bool)

    def __init__(self):
        super().__init__()
        self.entries, self.text, self.mode, self.shown = [], "", "grid", 0
        self.grid, self.table = DragList(), DragTree()
        self.grid.setViewMode(QListView.IconMode)
        self.grid.setIconSize(QSize(64, 64))
        self.grid.setGridSize(QSize(116, 108))
        self.grid.setResizeMode(QListView.Adjust)
        self.grid.setMovement(QListView.Static)
        self.grid.setWordWrap(True)
        self.grid.setTextElideMode(Qt.ElideMiddle)
        self.table.setHeaderLabels(["Name", "Size", "Modified"])
        self.table.setRootIsDecorated(False)
        self.table.setIconSize(QSize(22, 22))
        self.table.setColumnWidth(0, 380)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(0, Qt.AscendingOrder)
        for view in (self.grid, self.table):
            view.setSelectionMode(QAbstractItemView.ExtendedSelection)
            view.setContextMenuPolicy(Qt.CustomContextMenu)
            view.customContextMenuRequested.connect(lambda pos, v=view: self.menu(v, pos))
            view.itemDoubleClicked.connect(lambda item: self.open_entry(item.entry))
            view.itemSelectionChanged.connect(self.selection.emit)
            view.setDragEnabled(True)
            view.setAcceptDrops(True)
            view.setDragDropMode(QAbstractItemView.DragDrop)
            view.dropped.connect(self.dropped.emit)
            self.addWidget(view)

    def load(self, path, hidden=False):
        rows = []
        with os.scandir(path) as it:
            for e in it:
                if e.name.startswith(".") and not hidden:
                    continue
                try:
                    st = e.stat()
                    rows.append(Entry(Path(e.path), e.is_dir(), st.st_size, st.st_mtime))
                except OSError:
                    pass
        rows.sort(key=lambda r: (not r.is_dir, r.path.name.lower()))
        self.entries = rows

    def set_mode(self, mode):
        self.mode = mode
        self.fill()

    def fill(self, text=None):
        """Show the entries whose name contains text, in the current view only."""
        if text is not None:
            self.text = text.lower()
        shown = [e for e in self.entries if self.text in e.path.name.lower()]
        self.shown = len(shown)
        view = self.grid if self.mode == "grid" else self.table
        self.setCurrentWidget(view)
        view.clear()
        self.table.setSortingEnabled(False)
        for e in shown:
            icon = icons.icon_for(e.is_dir, e.path.name)
            if view is self.grid:
                item = Cell(icon, e.path.name)
                self.grid.addItem(item)
            else:
                size = "" if e.is_dir else core.human(e.size)
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(e.mtime))
                item = Row([e.path.name, size, when])
                item.setIcon(0, icon)
                self.table.addTopLevelItem(item)
            item.entry = e
        self.table.setSortingEnabled(True)

    def selected_entries(self):
        return [item.entry for item in self.currentWidget().selectedItems()]

    def selected(self):
        return [e.path for e in self.selected_entries()]

    def open_entry(self, entry):
        if entry.is_dir or core.is_archive(entry.path):
            self.opened.emit(entry.path)
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(entry.path)))

    def menu(self, view, pos):
        item = view.itemAt(pos)
        if item is None:
            return
        entry = item.entry
        menu = QMenu(self)
        menu.addAction("Open").triggered.connect(lambda: self.open_entry(entry))
        menu.addAction("Copy path").triggered.connect(
            lambda: QApplication.clipboard().setText(str(entry.path)))
        menu.exec(view.viewport().mapToGlobal(pos))
