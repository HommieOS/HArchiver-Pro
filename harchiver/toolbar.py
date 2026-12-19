"""The toolbar row under the address bar. Buttons only call run(action_name)."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QMenu, QToolButton
from . import icons
from .theme import TEXT

BUTTONS = [("new", "New"), ("compress", "Compress"), ("extract", "Extract"), ("copy", "Copy"),
           ("paste", "Paste"), ("delete", "Delete"), ("rename", "Rename"), ("undo", "Undo"),
           ("more", "More")]
MENUS = {"new": [("newfolder", "Folder"), ("newfile", "Text file")],
         "more": [("cut", "Cut"), ("duplicates", "Find duplicates"),
                  ("properties", "Properties"), ("hidden", "Show or hide hidden files")]}


def make_toolbar(run):
    bar = QFrame()
    bar.setObjectName("toolbar")
    bar.setFixedHeight(84)
    row = QHBoxLayout(bar)
    row.setContentsMargins(18, 0, 18, 0)
    row.setSpacing(4)
    for key, text in BUTTONS:
        btn = QToolButton()
        btn.setObjectName("tool")
        btn.setText(text)
        btn.setProperty("primary", key == "new")
        btn.setIcon(icons.tool_icon(key, "white" if key == "new" else TEXT))
        btn.setIconSize(QSize(24, 24))
        btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        if key in MENUS:
            menu = QMenu(btn)
            for action, label in MENUS[key]:
                menu.addAction(label).triggered.connect(lambda _=False, a=action: run(a))
            btn.setMenu(menu)
            btn.setPopupMode(QToolButton.InstantPopup)
        else:
            btn.clicked.connect(lambda _=False, a=key: run(a))
        row.addWidget(btn)
    row.addStretch(1)
    return bar
