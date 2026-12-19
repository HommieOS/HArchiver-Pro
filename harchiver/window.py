"""Frameless main window: custom title bar with tabs, sidebar, status bar, edge resizing."""
import shutil, sys
from pathlib import Path
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel,
                               QMainWindow, QMessageBox, QProgressBar, QPushButton, QStackedWidget,
                               QTabBar,
                               QVBoxLayout, QWidget)
from . import core, settings
from .actions import Actions
from .nav import ARCHIVES, Tab, kind_of, place
from .panel import SidePanel
from .toolbar import make_toolbar
from .theme import ORANGE, stylesheet

PLACES = ["This PC", "Home", "Downloads", "Documents", "Pictures", "Music", "Videos",
          "Recycle Bin", "Archives"]
EDGE = 6


class DropTabs(QTabBar):
    """Tab bar that accepts files dropped on a tab. Emits dropped(index, paths, copy)."""
    dropped = Signal(int, list, bool)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    dragMoveEvent = dragEnterEvent

    def dropEvent(self, e):
        index = self.tabAt(e.position().toPoint())
        paths = [Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        if index >= 0 and paths:
            self.dropped.emit(index, paths, bool(e.modifiers() & Qt.ControlModifier))
        e.acceptProposedAction()


class TitleBar(QFrame):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setObjectName("titlebar")
        self.setFixedHeight(48)
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 8, 8, 0)
        row.setSpacing(4)
        logo = QLabel("H")
        logo.setObjectName("logo")
        logo.setFixedSize(30, 30)
        logo.setAlignment(Qt.AlignCenter)
        brand = QLabel(f'Harchiver <span style="color:{ORANGE}">Pro</span>')
        brand.setObjectName("brand")
        brand.setContentsMargins(8, 0, 40, 0)
        self.tabs = DropTabs()
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        plus = QPushButton("+")
        plus.clicked.connect(lambda: win.new_tab())
        row.addWidget(logo)
        row.addWidget(brand)
        row.addWidget(self.tabs, 0, Qt.AlignBottom)
        row.addWidget(plus)
        row.addStretch(1)
        for text, name, action in (("-", "wc", win.showMinimized),
                                   ("[ ]", "wc", win.toggle_max),
                                   ("x", "wclose", win.close)):
            btn = QPushButton(text)
            btn.setObjectName(name)
            btn.setFixedSize(40, 32)
            btn.clicked.connect(action)
            row.addWidget(btn)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.win.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, e):
        self.win.toggle_max()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Harchiver Pro")
        self.resize(1280, 760)
        self.setMinimumSize(900, 560)
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.frame = QFrame()
        self.frame.setObjectName("frame")
        self.setCentralWidget(self.frame)
        col = QVBoxLayout(self.frame)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        self.title = TitleBar(self)
        col.addWidget(self.title)
        body = QHBoxLayout()
        body.setSpacing(0)
        body.addWidget(self.make_sidebar())
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        self.panel = SidePanel(lambda name: self.actions.do(name))
        body.addWidget(self.panel)
        col.addLayout(body, 1)
        use = shutil.disk_usage(Path.home())
        bar = QFrame()
        bar.setObjectName("statusbar")
        bar.setFixedHeight(36)
        row = QHBoxLayout(bar)
        row.setContentsMargins(18, 0, 18, 0)
        self.status = QLabel("Ready")
        space = QLabel(f"{core.human(use.free)} free of {core.human(use.total)}")
        for label in (self.status, space):
            label.setObjectName("status")
        self.progress = QProgressBar()
        self.progress.setFixedWidth(160)
        self.progress.setTextVisible(False)
        self.progress.hide()
        row.addWidget(self.status, 1)
        row.addWidget(self.progress)
        row.addWidget(space)
        col.addWidget(bar)
        self.title.tabs.currentChanged.connect(self.on_tab_changed)
        self.title.tabs.dropped.connect(self.on_tab_drop)
        for keys, action in (("Ctrl+T", self.new_tab), ("Ctrl+W", self.close_tab)):
            QShortcut(QKeySequence(keys), self).activated.connect(action)
        QApplication.instance().installEventFilter(self)
        self.actions = Actions(self)
        self.view, self.show_hidden = "grid", False
        self.restore()

    def make_sidebar(self):
        box = QFrame()
        box.setObjectName("sidebar")
        box.setFixedWidth(230)
        col = QVBoxLayout(box)
        col.setContentsMargins(14, 16, 14, 16)
        col.setSpacing(2)
        tag = QLabel("Organize, Compress, Extract")
        tag.setObjectName("tagline")
        tag.setContentsMargins(12, 0, 0, 12)
        col.addWidget(tag)
        self.group = QButtonGroup(box)
        for name in PLACES:
            btn = QPushButton(name)
            btn.setObjectName("nav")
            btn.setCheckable(True)
            btn.setChecked(name == PLACES[0])
            btn.clicked.connect(lambda _=False, n=name: self.stack.currentWidget().go(place(n)))
            self.group.addButton(btn)
            col.addWidget(btn)
        col.addStretch(1)
        return box

    def new_tab(self, path=None):
        """Open a tab on the This PC page, or on a folder when a path is given."""
        tab = Tab(self.view, self.show_hidden)
        tab.insert_toolbar(make_toolbar(self.actions.do))
        tab.action.connect(self.actions.do)
        tab.changed.connect(lambda: self.show_panel(tab))
        tab.extract.connect(self.actions.extract_some)
        tab.dropped.connect(self.actions.drop)
        self.stack.addWidget(tab)
        tabs = self.title.tabs
        i = tabs.addTab("This PC")
        close = QPushButton("x")
        close.setObjectName("tabclose")
        close.setFixedSize(20, 20)
        close.clicked.connect(lambda: self.close_tab(self.stack.indexOf(tab)))
        tabs.setTabButton(i, QTabBar.RightSide, close)
        tab.titled.connect(lambda text: tabs.setTabText(self.stack.indexOf(tab), text))
        tab.info.connect(self.status.setText)
        tab.moved.connect(lambda name: self.sync(tab, name))
        tabs.setCurrentIndex(i)
        if not tab.go(path):
            tab.go(None)

    def close_tab(self, index=None):
        tabs = self.title.tabs
        index = tabs.currentIndex() if index is None else index
        if tabs.count() == 1:
            return self.status.setText("The last tab stays open")
        page = self.stack.widget(index)
        self.stack.removeWidget(page)
        tabs.removeTab(index)
        page.deleteLater()
        self.stack.setCurrentIndex(tabs.currentIndex())

    def on_tab_changed(self, i):
        self.stack.setCurrentIndex(i)
        tab = self.stack.widget(i)
        if tab is not None:
            self.sync(tab, tab.where)
            self.show_panel(tab)

    def sync(self, tab, name):
        """Highlight the sidebar entry that matches the visible tab's folder."""
        if tab is not self.stack.currentWidget():
            return
        self.group.setExclusive(False)
        for btn in self.group.buttons():
            btn.setChecked(btn.text() == name)
        self.group.setExclusive(True)

    def show_panel(self, tab):
        if tab is self.stack.currentWidget():
            self.panel.show_tab(tab)

    def all_tabs(self):
        return [self.stack.widget(i) for i in range(self.stack.count())]

    def toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def changeEvent(self, e):
        if e.type() == QEvent.WindowStateChange and hasattr(self, "title"):
            for w in (self.frame, self.title):
                w.setProperty("maxed", self.isMaximized())
                w.style().unpolish(w)
                w.style().polish(w)
        super().changeEvent(e)

    def eventFilter(self, obj, ev):
        """Resize from any window edge by asking the OS to do it."""
        kind = ev.type()
        if kind not in (QEvent.MouseMove, QEvent.MouseButtonPress) or self.isMaximized():
            return False
        if not isinstance(obj, QWidget) or obj.window() is not self:
            return False
        p = self.mapFromGlobal(ev.globalPosition().toPoint())
        l, r = p.x() < EDGE, p.x() > self.width() - EDGE
        t, b = p.y() < EDGE, p.y() > self.height() - EDGE
        if not (l or r or t or b):
            if kind == QEvent.MouseMove:
                self.unsetCursor()
            return False
        if kind == QEvent.MouseMove:
            diag, anti = (l and t) or (r and b), (r and t) or (l and b)
            self.setCursor(Qt.SizeFDiagCursor if diag else Qt.SizeBDiagCursor if anti
                           else Qt.SizeHorCursor if (l or r) else Qt.SizeVerCursor)
            return False
        if ev.button() != Qt.LeftButton:
            return False
        edges = Qt.Edge(0)
        for on, edge in ((l, Qt.LeftEdge), (r, Qt.RightEdge), (t, Qt.TopEdge),
                         (b, Qt.BottomEdge)):
            if on:
                edges |= edge
        self.windowHandle().startSystemResize(edges)
        return True

    def place_from(self, text):
        """Turn a saved tab location back into a path, or None when it is gone."""
        if text == "archives":
            return ARCHIVES
        path = Path(text)
        ok = path.is_absolute() and (path.is_dir() or kind_of(path) == "archive")
        return path if ok else None

    def restore(self):
        """Reopen the tabs and window size saved by the last session."""
        data = settings.load()
        size = data.get("size")
        if isinstance(size, list) and len(size) == 2 and all(isinstance(n, int) for n in size):
            self.resize(max(900, size[0]), max(560, size[1]))
        self.view = "list" if data.get("view") == "list" else "grid"
        self.show_hidden = data.get("hidden") is True
        saved = data.get("tabs") if isinstance(data.get("tabs"), list) else []
        for text in [t for t in saved if isinstance(t, str)][:20] or ["pc"]:
            self.new_tab(self.place_from(text))
        current = data.get("current")
        if isinstance(current, int) and 0 <= current < self.title.tabs.count():
            self.title.tabs.setCurrentIndex(current)
        if data.get("maximized") is True:
            self.showMaximized()

    def on_tab_drop(self, index, paths, copy):
        tab = self.stack.widget(index)
        if tab is not None and kind_of(tab.path) == "folder":
            self.actions.drop(paths, tab.path, copy)
        else:
            self.status.setText("Drop files on a tab that shows a folder")

    def closeEvent(self, e):
        worker = self.actions.worker
        if worker is not None:
            ask = "A task is still running. Wait for it to finish and quit?"
            if QMessageBox.question(self, "Harchiver Pro", ask) != QMessageBox.Yes:
                return e.ignore()
            worker.wait()
        tab, geo = self.stack.currentWidget(), self.normalGeometry()
        where = ["pc" if t.path is None else "archives" if t.path == ARCHIVES else str(t.path)
                 for t in self.all_tabs()]
        settings.save({"tabs": where, "current": self.title.tabs.currentIndex(),
                       "size": [geo.width(), geo.height()], "maximized": self.isMaximized(),
                       "view": tab.folder.mode, "hidden": tab.hidden})
        e.accept()


def run():
    app = QApplication(sys.argv)
    app.setStyleSheet(stylesheet())
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
