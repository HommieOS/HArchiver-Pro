"""Right-hand panel: quick actions, details of the selection, and a file preview."""
import os, time
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QGridLayout, QFrame, QLabel, QPlainTextEdit, QPushButton,
                               QStackedWidget, QVBoxLayout)
from . import core, icons
from .nav import heading, kind_of

PIXMAPS = icons.IMAGES - {"svg"}
LIMIT = 25 * 1024 * 1024
HINT = "Select a file to see a preview."
QUICK = [("compress", "Create Archive"), ("extract", "Extract Archive"),
         ("duplicates", "Scan for Duplicates"), ("rename", "Rename or Bulk Rename")]


class SidePanel(QFrame):
    def __init__(self, run):
        super().__init__()
        self.setObjectName("sidepanel")
        self.setFixedWidth(262)
        col = QVBoxLayout(self)
        col.setContentsMargins(16, 18, 16, 16)
        col.setSpacing(8)
        col.addWidget(heading("Quick Actions"))
        for i, (key, text) in enumerate(QUICK):
            btn = QPushButton(text)
            btn.setObjectName("quick")
            btn.setProperty("primary", i == 0)
            btn.clicked.connect(lambda _=False, k=key: run(k))
            col.addWidget(btn)
        col.addWidget(heading("Details"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setColumnStretch(1, 1)
        self.values = {}
        for row, key in enumerate(("Name", "Type", "Size", "Modified")):
            label, value = QLabel(key), QLabel()
            label.setObjectName("muted")
            value.setWordWrap(True)
            value.setTextInteractionFlags(Qt.TextSelectableByMouse)
            grid.addWidget(label, row, 0, Qt.AlignTop)
            grid.addWidget(value, row, 1)
            self.values[key] = value
        col.addLayout(grid)
        col.addWidget(heading("Preview"))
        self.note, self.image, self.text = QLabel(), QLabel(), QPlainTextEdit()
        self.note.setObjectName("muted")
        self.note.setWordWrap(True)
        self.note.setAlignment(Qt.AlignTop)
        self.image.setAlignment(Qt.AlignCenter)
        self.text.setReadOnly(True)
        self.text.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.pages = QStackedWidget()
        for page in (self.note, self.image, self.text):
            self.pages.addWidget(page)
        col.addWidget(self.pages, 1)

    def fill(self, name, kind, size, when, note=HINT):
        for key, text in zip(self.values, (name, kind, size, when)):
            self.values[key].setText(text)
        self.note.setText(note)
        self.pages.setCurrentWidget(self.note)

    def show_tab(self, tab):
        """Describe the selection in a tab, or the folder itself when nothing is selected."""
        kind = kind_of(tab.path)
        if kind != "folder":
            names = {"pc": ("This PC", "Devices and folders"),
                     "archives": ("Archives", "Recent archives")}
            shown, what = names.get(kind) or (tab.path.name, "Archive")
            return self.fill(shown, what, "", "")
        entries = tab.folder.selected_entries()
        if not entries:
            return self.fill(tab.path.name or str(tab.path), "Folder", f"{tab.folder.shown} items", "")
        if len(entries) > 1:
            total = sum(e.size for e in entries if not e.is_dir)
            note = " (files only)" if any(e.is_dir for e in entries) else ""
            return self.fill(f"{len(entries)} items", "Selection", core.human(total) + note, "", "")
        e = entries[0]
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(e.mtime))
        if e.is_dir:
            try:
                size = f"{len(os.listdir(e.path))} items"
            except OSError:
                size = ""
            return self.fill(e.path.name, "Folder", size, when, "Double-click to open this folder.")
        ext = e.path.suffix.lstrip(".").upper()
        self.fill(e.path.name, f"{ext} file" if ext else "File", core.human(e.size), when, "")
        self.preview(e)

    def preview(self, e):
        if not e.path.is_file():
            return self.note.setText("Not a regular file. No preview.")
        if e.path.suffix.lower().lstrip(".") in PIXMAPS and e.size <= LIMIT:
            pm = QPixmap(str(e.path))
            if pm.isNull():
                return self.note.setText("This image cannot be previewed.")
            self.image.setPixmap(pm.scaled(230, 230, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            return self.pages.setCurrentWidget(self.image)
        try:
            with open(e.path, "rb") as f:
                data = f.read(8000)
        except OSError as err:
            return self.note.setText(str(err))
        if b"\0" in data:
            return self.note.setText("Binary file. No preview.")
        self.text.setPlainText(data.decode("utf-8", "replace"))
        self.pages.setCurrentWidget(self.text)
