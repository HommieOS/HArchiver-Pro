"""Colors and the Qt style sheet. Change the look here, nowhere else."""
BLACK, PANEL, CARD, LINE = "#050608", "#0b0e14", "#111623", "#1c2538"
BLUE, ORANGE, TEXT, MUTED = "#1e6fff", "#ff8c1a", "#e8edf7", "#9fb0cc"


def stylesheet():
    return f"""
* {{ font-family: "Segoe UI", "Inter", sans-serif; font-size: 13px; color: {TEXT}; }}
#frame {{ background: {BLACK}; border: 1px solid {LINE}; border-radius: 14px; }}
#frame[maxed="true"] {{ border-radius: 0; }}
#titlebar {{ background: #080a10; border-bottom: 1px solid {LINE};
  border-top-left-radius: 14px; border-top-right-radius: 14px; }}
#titlebar[maxed="true"] {{ border-radius: 0; }}
#logo {{ background: {BLUE}; border-radius: 8px; font-weight: 800; }}
#brand {{ font-size: 16px; font-weight: 600; }}
#sidebar {{ background: #080a10; border-right: 1px solid {LINE}; }}
#tagline, #status {{ color: {MUTED}; font-size: 12px; }}
#statusbar {{ background: #080a10; border-top: 1px solid {LINE}; }}
#page {{ background: {PANEL}; }}
#navbar {{ background: #080a10; border-bottom: 1px solid {LINE}; }}
#heading {{ font-size: 14px; font-weight: 600; margin-top: 6px; }}
QLineEdit {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 9px; padding: 7px 12px;
  selection-background-color: {BLUE}; }}
QLineEdit:focus {{ border: 1px solid {BLUE}; }}
QLineEdit:disabled {{ color: #3b4760; }}
QPushButton#navbtn {{ font-size: 17px; padding: 0; }}
QPushButton#navbtn:disabled {{ color: #3b4760; }}
QPushButton#tile, QPushButton#card {{ background: {CARD}; border: 1px solid {LINE};
  border-radius: 10px; text-align: left; }}
QPushButton#tile {{ text-align: center; }}
QPushButton#tile:hover, QPushButton#card:hover {{ border-color: {ORANGE}; }}
QProgressBar {{ background: {LINE}; border: 0; border-radius: 4px; max-height: 9px; }}
QProgressBar::chunk {{ background: {BLUE}; border-radius: 4px; }}
QProgressBar[warn="true"]::chunk {{ background: {ORANGE}; }}
QListWidget, QTreeWidget {{ background: {PANEL}; border: 0; padding: 8px 18px; outline: 0; }}
QListWidget::item {{ padding: 6px; border-radius: 8px; }}
QTreeWidget::item {{ padding: 5px 4px; }}
QListWidget::item:hover, QTreeWidget::item:hover {{ background: {CARD}; }}
QListWidget::item:selected, QTreeWidget::item:selected {{ background: {BLUE}; color: white; }}
QHeaderView::section {{ background: {PANEL}; color: {MUTED}; border: 0;
  border-bottom: 1px solid {LINE}; padding: 8px 10px; }}
QPushButton#seg {{ padding: 6px 14px; color: {MUTED}; }}
QPushButton#seg:checked {{ background: {BLUE}; color: white; }}
QMenu {{ background: {CARD}; border: 1px solid {LINE}; padding: 4px; }}
QMenu::item {{ padding: 7px 22px; border-radius: 6px; }}
QMenu::item:selected {{ background: {BLUE}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle {{ background: {LINE}; border-radius: 5px; min-height: 30px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
#toolbar {{ background: #080a10; border-bottom: 1px solid {LINE}; }}
QToolButton#tool {{ padding: 8px 10px; border: 0; border-radius: 10px; min-width: 58px; }}
QToolButton#tool:hover {{ background: {CARD}; }}
QToolButton#tool[primary="true"] {{ background: {BLUE}; color: white; }}
QToolButton#tool::menu-indicator {{ image: none; }}
QDialog {{ background: {PANEL}; }}
QDialog QPushButton {{ background: {CARD}; border: 1px solid {LINE}; padding: 6px 16px; }}
QDialog QPushButton:hover {{ border-color: {ORANGE}; }}
#sidepanel {{ background: #080a10; border-left: 1px solid {LINE}; }}
QLabel#muted {{ color: {MUTED}; }}
QPushButton#quick {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 9px;
  padding: 10px 14px; text-align: left; }}
QPushButton#quick:hover {{ border-color: {ORANGE}; }}
QPushButton#quick[primary="true"] {{ background: {BLUE}; border-color: {BLUE}; color: white; }}
QPlainTextEdit {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 8px; padding: 6px;
  font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 12px; }}
QPushButton {{ background: transparent; border: 0; border-radius: 8px; padding: 6px 10px; }}
QPushButton:hover {{ background: {CARD}; }}
QPushButton#nav {{ text-align: left; padding: 9px 12px; color: {MUTED}; }}
QPushButton#nav:checked {{ background: {BLUE}; color: white; }}
QPushButton#wclose:hover {{ background: #d9382c; }}
QPushButton#tabclose {{ padding: 0; color: {MUTED}; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{ color: {MUTED}; padding: 9px 12px 9px 18px; border-top: 2px solid transparent;
  border-top-left-radius: 10px; border-top-right-radius: 10px; }}
QTabBar::tab:selected {{ background: {PANEL}; color: {TEXT}; border-top: 2px solid {ORANGE}; }}
"""
