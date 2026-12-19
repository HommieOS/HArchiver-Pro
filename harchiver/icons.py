"""Vector icons drawn in code, so the app ships no image files."""
from functools import lru_cache
from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtSvg import QSvgRenderer
from .theme import BLACK, BLUE, ORANGE, TEXT

ARCHIVES = {"zip", "7z", "rar", "tar", "gz", "bz2", "xz"}
IMAGES = {"png", "jpg", "jpeg", "gif", "webp", "svg", "bmp"}


def _canvas():
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    return pm, p


@lru_cache(maxsize=None)
def folder_icon():
    pm, p = _canvas()
    p.setBrush(QColor(BLUE))
    p.drawRoundedRect(QRectF(6, 12, 24, 14), 4, 4)
    p.drawRoundedRect(QRectF(6, 18, 52, 36), 6, 6)
    p.end()
    return QIcon(pm)


@lru_cache(maxsize=None)
def file_icon(ext):
    color = ORANGE if ext in ARCHIVES else BLUE if ext in IMAGES else "#5b6b8a"
    pm, p = _canvas()
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(14, 6, 36, 52), 5, 5)
    fold = QPainterPath()
    fold.moveTo(38, 6)
    fold.lineTo(50, 18)
    fold.lineTo(38, 18)
    fold.closeSubpath()
    p.setBrush(QColor(0, 0, 0, 90))
    p.drawPath(fold)
    font = QFont("Segoe UI")
    font.setPixelSize(12)
    font.setBold(True)
    p.setFont(font)
    p.setPen(QColor(BLACK if color == ORANGE else "white"))
    p.drawText(QRectF(14, 30, 36, 22), Qt.AlignCenter, ext[:4].upper())
    p.end()
    return QIcon(pm)


def icon_for(is_dir, name):
    if is_dir:
        return folder_icon()
    return file_icon(name.rsplit(".", 1)[-1].lower() if "." in name else "")


TOOLS = {
    "new": "M12 5v14M5 12h14", "compress": "M4 7l8-4 8 4v10l-8 4-8-4zM12 3v18",
    "extract": "M12 16V4M7 9l5-5 5 5M5 20h14", "copy": "M9 9h10v11H9zM5 15V4h10",
    "paste": "M8 5h8v3H8zM6 7H5v14h14V7h-1", "delete": "M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13",
    "rename": "M4 20h4L19 9l-4-4L4 16z", "undo": "M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3",
    "more": "M5 12h.01M12 12h.01M19 12h.01",
}


@lru_cache(maxsize=None)
def tool_icon(name, color=TEXT):
    width = 3.4 if name == "more" else 1.8
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
           f'stroke-linejoin="round"><path d="{TOOLS[name]}"/></svg>')
    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray(svg.encode())).render(p)
    p.end()
    return QIcon(pm)
