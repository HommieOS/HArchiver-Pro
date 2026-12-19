"""One browser tab: history, address and search bars, the This PC page and a folder page."""
from pathlib import Path
from PySide6.QtCore import QStandardPaths as SP
from PySide6.QtCore import QStorageInfo, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QProgressBar, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)
from . import core, recent
from .archives import ArchivePage, RecentPage
from .views import FolderPage

FOLDERS = ["Desktop", "Downloads", "Documents", "Pictures", "Music", "Videos"]
KINDS = {"Home": SP.HomeLocation, "Desktop": SP.DesktopLocation,
         "Downloads": SP.DownloadLocation, "Documents": SP.DocumentsLocation,
         "Pictures": SP.PicturesLocation, "Music": SP.MusicLocation,
         "Videos": SP.MoviesLocation}
SKIP = ("/proc", "/sys", "/dev", "/run", "/snap", "/boot")
KEYS = [("Ctrl+C", "copy"), ("Ctrl+X", "cut"), ("Ctrl+V", "paste"), ("Delete", "delete"),
        ("F2", "rename"), ("Ctrl+Z", "undo"), ("Ctrl+Shift+N", "newfolder")]


ARCHIVES = Path("<Archives>")


def kind_of(path):
    """pc, archives, archive (a file we can browse) or folder."""
    if path is None:
        return "pc"
    if path == ARCHIVES:
        return "archives"
    return "archive" if core.is_archive(path) and path.is_file() else "folder"


def place(name):
    """Map a sidebar name to a folder. None means the This PC page."""
    if name == "This PC":
        return None
    if name == "Archives":
        return ARCHIVES
    if name == "Recycle Bin":
        core.TRASH.mkdir(exist_ok=True)
        return core.TRASH
    return Path(SP.writableLocation(KINDS[name]))


def drives():
    out = []
    for v in QStorageInfo.mountedVolumes():
        root = v.rootPath()
        if v.isValid() and v.isReady() and v.bytesTotal() > 0 and not root.startswith(SKIP):
            label = f"{v.name()} ({root})" if v.name() else root
            out.append((label, root, v.bytesFree(), v.bytesTotal()))
    return out


def place_name(path):
    """The sidebar entry that matches a folder, or an empty string."""
    if path is None:
        return "This PC"
    if path == ARCHIVES:
        return "Archives"
    if path == core.TRASH:
        return "Recycle Bin"
    for name, kind in KINDS.items():
        if Path(SP.writableLocation(kind)) == path:
            return name
    return ""


def heading(text):
    label = QLabel(text)
    label.setObjectName("heading")
    return label


class ThisPCPage(QFrame):
    opened = Signal(object)

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        self.col = QVBoxLayout(self)
        self.col.setContentsMargins(24, 18, 24, 18)
        self.col.setSpacing(10)

    def fill(self):
        """Rebuild the page so drive usage is fresh. Returns the number of drives."""
        while self.col.count():
            item = self.col.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.col.addWidget(heading(f"Folders ({len(FOLDERS)})"))
        grid = QWidget()
        row = QGridLayout(grid)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        for i, name in enumerate(FOLDERS):
            tile = QPushButton(name)
            tile.setObjectName("tile")
            tile.setFixedSize(112, 84)
            tile.clicked.connect(lambda _=False, n=name: self.opened.emit(place(n)))
            row.addWidget(tile, 0, i)
        row.setColumnStretch(len(FOLDERS), 1)
        self.col.addWidget(grid)
        vols = drives()
        self.col.addWidget(heading(f"Devices and Drives ({len(vols)})"))
        cards = QWidget()
        row = QGridLayout(cards)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        for i, (label, root, free, total) in enumerate(vols):
            card = QPushButton()
            card.setObjectName("card")
            card.setFixedHeight(76)
            card.clicked.connect(lambda _=False, r=root: self.opened.emit(Path(r)))
            inner = QVBoxLayout(card)
            name, info, bar = QLabel(label), QLabel(), QProgressBar()
            used = round(100 * (total - free) / total)
            bar.setValue(used)
            bar.setTextVisible(False)
            bar.setProperty("warn", used >= 80)
            info.setText(f"{core.human(free)} free of {core.human(total)}")
            for w in (name, info, bar):
                w.setAttribute(Qt.WA_TransparentForMouseEvents)
                inner.addWidget(w)
            row.addWidget(card, i // 3, i % 3)
        self.col.addWidget(cards)
        self.col.addStretch(1)
        return len(vols)


class Tab(QWidget):
    titled = Signal(str)
    info = Signal(str)
    moved = Signal(str)
    action = Signal(str)
    changed = Signal()
    extract = Signal(object, list)
    dropped = Signal(list, object, bool)

    def __init__(self, view="grid", hidden=False):
        super().__init__()
        self.hist, self.pos, self.path = [], -1, None
        self.hidden, self.where = hidden, ""
        col = self.col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        bar = QFrame()
        bar.setObjectName("navbar")
        bar.setFixedHeight(56)
        row = QHBoxLayout(bar)
        row.setContentsMargins(18, 0, 18, 0)
        row.setSpacing(8)
        self.buttons = {}
        for key, text, action in (("back", "\u2190", self.back),
                                  ("forward", "\u2192", self.forward),
                                  ("up", "\u2191", self.up),
                                  ("refresh", "\u21bb", self.refresh)):
            btn = QPushButton(text)
            btn.setObjectName("navbtn")
            btn.setFixedSize(36, 32)
            btn.clicked.connect(action)
            row.addWidget(btn)
            self.buttons[key] = btn
        self.address = QLineEdit()
        self.address.returnPressed.connect(self.typed)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter this folder...")
        self.search.setFixedWidth(230)
        self.search.textChanged.connect(self.filter)
        row.addWidget(self.address, 1)
        modes = QButtonGroup(self)
        for mode, text in (("grid", "Grid"), ("list", "List")):
            seg = QPushButton(text)
            seg.setObjectName("seg")
            seg.setCheckable(True)
            seg.setChecked(mode == view)
            seg.clicked.connect(lambda _=False, m=mode: self.folder.set_mode(m))
            modes.addButton(seg)
            row.addWidget(seg)
        row.addWidget(self.search)
        self.pages = QStackedWidget()
        self.pc, self.folder, self.recents = ThisPCPage(), FolderPage(), RecentPage()
        self.folder.mode = view
        self.browser = ArchivePage()
        self.pages.addWidget(self.browser)
        self.browser.extract.connect(self.extract.emit)
        for page in (self.pc, self.folder, self.recents):
            self.pages.addWidget(page)
            page.opened.connect(self.go)
        self.folder.selection.connect(self.on_selection)
        self.folder.dropped.connect(self.on_drop)
        keys = QShortcut(QKeySequence("Ctrl+H"), self)
        keys.setContext(Qt.WidgetWithChildrenShortcut)
        keys.activated.connect(self.toggle_hidden)
        for combo, name in KEYS:
            key = QShortcut(QKeySequence(combo), self.folder)
            key.setContext(Qt.WidgetWithChildrenShortcut)
            key.activated.connect(lambda n=name: self.action.emit(n))
        col.addWidget(bar)
        col.addWidget(self.pages, 1)

    def go(self, path, push=True):
        """Open a folder, an archive, the Archives page, or This PC when path is None."""
        kind = kind_of(path)
        try:
            if kind == "folder":
                self.folder.load(path, self.hidden)
            elif kind == "archive":
                self.browser.load(path)
        except Exception as err:
            self.info.emit(f"Cannot open {path}: {getattr(err, 'strerror', None) or err}")
            return False
        if kind == "folder":
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)
        elif kind == "archive":
            recent.add(path)
        self.path = path
        if push:
            self.hist = self.hist[:self.pos + 1] + [path]
            self.pos = len(self.hist) - 1
        self.render()
        return True

    def label(self):
        return {"pc": "This PC", "archives": "Archives"}.get(kind_of(self.path), str(self.path))

    def render(self):
        here, kind = self.path, kind_of(self.path)
        self.address.setText(self.label())
        self.search.setEnabled(kind == "folder")
        if kind == "pc":
            self.info.emit(f"{self.pc.fill()} drives")
            page = self.pc
        elif kind == "archives":
            self.info.emit(f"{self.recents.fill()} recent archives")
            page = self.recents
        elif kind == "archive":
            self.info.emit(self.browser.title.text())
            page = self.browser
        else:
            self.folder.fill("")
            self.info.emit(self.summary())
            page = self.folder
        self.pages.setCurrentWidget(page)
        self.titled.emit(self.label() if kind in ("pc", "archives") else here.name or str(here))
        self.where = place_name(here)
        self.moved.emit(self.where)
        self.changed.emit()
        self.buttons["back"].setEnabled(self.pos > 0)
        self.buttons["forward"].setEnabled(self.pos < len(self.hist) - 1)
        self.buttons["up"].setEnabled(here is not None)

    def step(self, delta):
        i = self.pos + delta
        if 0 <= i < len(self.hist):
            old, self.pos = self.pos, i
            if not self.go(self.hist[i], push=False):
                self.pos = old

    def back(self):
        self.step(-1)

    def forward(self):
        self.step(1)

    def up(self):
        if self.path is None:
            return
        parent = self.path.parent
        self.go(None if self.path == ARCHIVES or parent == self.path else parent)

    def refresh(self):
        self.go(self.path, push=False)

    def typed(self):
        text = self.address.text().strip()
        if text.lower() in ("", "this pc"):
            return self.go(None)
        if text.lower() == "archives":
            return self.go(ARCHIVES)
        folder = Path(text).expanduser()
        if folder.is_dir() or (folder.is_file() and core.is_archive(folder)):
            self.go(folder)
        else:
            self.info.emit(f"Not a folder: {text}")
            self.address.setText(self.label())

    def filter(self, text):
        if kind_of(self.path) == "folder":
            self.folder.fill(text)
            self.info.emit(self.summary())

    def summary(self):
        n = len(self.folder.selected()) if kind_of(self.path) == "folder" else 0
        return f"{self.folder.shown} items" + (f" | {n} selected" if n else "")

    def toggle_hidden(self):
        self.hidden = not self.hidden
        self.refresh()

    def insert_toolbar(self, widget):
        self.col.insertWidget(1, widget)

    def on_selection(self):
        self.info.emit(self.summary())
        self.changed.emit()

    def on_drop(self, paths, target, copy):
        self.dropped.emit(paths, target or self.path, copy)
