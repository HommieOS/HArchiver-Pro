"""Archive pages: browse inside an archive, and list recently used archives."""
from pathlib import Path
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QFrame, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QPushButton, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout)
from . import core, icons, recent


def title(text=""):
    label = QLabel(text)
    label.setObjectName("heading")
    return label


class ArchivePage(QFrame):
    """Lists the members of one archive. Emits extract(archive, names); no names means all."""
    extract = Signal(object, list)

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        self.path = None
        col = QVBoxLayout(self)
        col.setContentsMargins(24, 18, 24, 18)
        col.setSpacing(10)
        top = QHBoxLayout()
        self.title = title()
        top.addWidget(self.title, 1)
        for text, primary in (("Extract selected", True), ("Extract all", False)):
            btn = QPushButton(text)
            btn.setObjectName("quick")
            btn.setProperty("primary", primary)
            btn.clicked.connect(lambda _=False, p=primary: self.send(p))
            top.addWidget(btn)
        col.addLayout(top)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Name", "Size"])
        self.tree.setRootIsDecorated(False)
        self.tree.setIconSize(self.tree.iconSize().expandedTo(self.tree.iconSize()))
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setColumnWidth(0, 420)
        col.addWidget(self.tree, 1)

    def load(self, path):
        rows = core.list_archive(path)
        self.path = path
        self.tree.clear()
        for name, size, is_dir in rows:
            item = QTreeWidgetItem([name, "" if is_dir else core.human(size)])
            item.setIcon(0, icons.icon_for(is_dir, name))
            item.setData(0, Qt.UserRole, name)
            self.tree.addTopLevelItem(item)
        note = f", showing the first {core.MAX_LISTED}" if len(rows) >= core.MAX_LISTED else ""
        self.title.setText(f"{path.name} ({len(rows)} entries{note})")

    def send(self, selected_only):
        names = [i.data(0, Qt.UserRole) for i in self.tree.selectedItems()] if selected_only else []
        self.extract.emit(self.path, names)


class RecentPage(QFrame):
    opened = Signal(object)

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        col = QVBoxLayout(self)
        col.setContentsMargins(24, 18, 24, 18)
        col.addWidget(title("Recent Archives"))
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda i: self.opened.emit(Path(i.data(Qt.UserRole))))
        col.addWidget(self.list, 1)

    def fill(self):
        """Reload the list. Returns how many archives it shows."""
        self.list.clear()
        paths = recent.load()
        for p in paths:
            item = QListWidgetItem(icons.file_icon(p.suffix.lstrip(".").lower()),
                                   f"{p.name}      {p.parent}")
            item.setData(Qt.UserRole, str(p))
            self.list.addItem(item)
        if not paths:
            note = QListWidgetItem("No archives yet. Ones you create or open appear here.")
            note.setFlags(Qt.NoItemFlags)
            self.list.addItem(note)
        return len(paths)
