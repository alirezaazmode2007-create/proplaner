"""تم تیره حرفه‌ای — QSS سراسری و پالت رنگی."""
from __future__ import annotations

import sys
from pathlib import Path

ACCENT = "#7c5cff"        # بنفش اصلی
ACCENT_2 = "#00d4aa"      # سبز فیروزه‌ای
BG = "#12141d"            # پس‌زمینه اصلی
BG_CARD = "#1a1e2e"       # کارت‌ها
BG_ELEV = "#222740"       # عناصر بالاتر
BORDER = "#2e3450"
TEXT = "#e8eaf2"
TEXT_DIM = "#8b91a8"

GREEN = "#2ecc71"
ORANGE = "#f59e0b"
RED = "#ef4444"
BLUE = "#4f8cff"

FONT_FAMILY = "'Vazirmatn', 'IRANSans', 'Segoe UI', 'Tahoma'"

def _resolve_assets_dir() -> Path:
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        candidate = Path(bundle_dir) / "assets"
        if candidate.is_dir():
            return candidate
    return Path(__file__).resolve().parent.parent / "assets"


_ASSETS_DIR = _resolve_assets_dir()


def _asset_url(name: str) -> str:
    return (_ASSETS_DIR / name).as_posix()


def asset_url(name: str) -> str:
    """مسیر مطلق فایل‌های assets برای استفاده در QSS."""
    return _asset_url(name)


def setup_application(app) -> None:
    """تنظیمات سراسری Qt: ترجمه فارسی دیالوگ‌های استاندارد + ارقام فارسی."""
    if app is None or getattr(app, "_planner_setup_done", False):
        return
    from PyQt6.QtCore import QLibraryInfo, QLocale, QTranslator

    QLocale.setDefault(QLocale(QLocale.Language.Persian, QLocale.Country.Iran))
    translator = QTranslator(app)
    translations = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load("qtbase_fa", translations):
        app.installTranslator(translator)
        app._planner_translator = translator  # نگه‌داشتن مرجع برای جلوگیری از GC
    app._planner_setup_done = True


def stylesheet() -> str:
    return f"""
* {{
    font-family: {FONT_FAMILY};
    outline: none;
}}
QMainWindow, QWidget {{
    background-color: {BG};
    color: {TEXT};
    font-size: 13px;
}}
QLabel {{ background: transparent; }}
QLabel#h1 {{ font-size: 21px; font-weight: 800; }}
QLabel#h2 {{ font-size: 16px; font-weight: 700; }}
QLabel#dim {{ color: {TEXT_DIM}; }}
QLabel#accent {{ color: {ACCENT_2}; font-weight: 700; }}

/* ---------- کارت ---------- */
QFrame#card {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 14px;
}}
QFrame#card:hover {{
    border: 1px solid #3d466e;
}}
QLabel#kpiValue {{
    font-size: 26px; font-weight: 800; color: {ACCENT_2}; background: transparent;
}}
QLabel#kpiTitle {{
    font-size: 12px; color: {TEXT_DIM}; background: transparent;
}}

/* ---------- نوار کنار ---------- */
QWidget#sidebar {{
    background-color: {BG_CARD};
    border-left: 1px solid {BORDER};
}}
QWidget#sidebarInner {{
    background: transparent;
}}
QWidget#sidebar QScrollArea, QWidget#sidebar QScrollArea > QWidget > QWidget {{
    background: transparent;
    border: none;
}}
QPushButton#navBtn {{
    text-align: right;
    padding: 8px 16px;
    border: none;
    border-radius: 10px;
    color: {TEXT_DIM};
    font-size: 14px;
    font-weight: 600;
    background: transparent;
}}
QPushButton#navBtn:hover {{
    background: {BG_ELEV};
    color: {TEXT};
}}
QPushButton#navBtn:checked {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ACCENT}, stop:1 #5b3fd6);
    color: white;
}}

/* ---------- دکمه‌ها ---------- */
QPushButton {{
    background-color: {BG_ELEV};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 600;
}}
QPushButton:hover {{
    border: 1px solid {ACCENT};
    background-color: #262c4a;
}}
QPushButton:pressed {{ background-color: {BG_CARD}; }}
QPushButton:disabled {{
    color: {TEXT_DIM}; border-color: {BORDER}; background-color: {BG_CARD};
}}
QPushButton#primary {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ACCENT}, stop:1 #5b3fd6);
    color: white; border: none;
}}
QPushButton#primary:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #8d70ff, stop:1 #6a4de0);
}}
QPushButton#danger {{
    background: transparent; color: {RED}; border: 1px solid {RED};
}}
QPushButton#danger:hover {{ background: rgba(239,68,68,0.12); }}
QPushButton#success {{
    background: rgba(46,204,113,0.15); color: {GREEN}; border: 1px solid {GREEN};
}}
/* دکمه‌های فقط-آیکون (ویرایش/حذف/انجام): padding کم تا ایموجی در عرض ثابت بریده نشود */
QPushButton#iconBtn {{ padding: 3px; font-size: 14px; }}
QPushButton#iconBtnDanger {{
    background: transparent; color: {RED}; border: 1px solid {RED};
    padding: 3px; font-size: 14px;
}}
QPushButton#iconBtnDanger:hover {{ background: rgba(239,68,68,0.12); }}

/* ---------- ورودی‌ها ---------- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {{
    background-color: {BG_ELEV};
    border: 1px solid {BORDER};
    border-radius: 9px;
    padding: 7px 10px;
    color: {TEXT};
    selection-background-color: {ACCENT};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
    border: 1px solid {ACCENT};
}}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{
    image: url("{_asset_url('arrow-down.svg')}");
    width: 10px; height: 6px;
}}
QComboBox QAbstractItemView {{
    background-color: {BG_ELEV};
    border: 1px solid {BORDER};
    selection-background-color: {ACCENT};
    selection-color: white;
}}

/* ---------- جدول و درخت ---------- */
QTreeWidget, QTableWidget, QListWidget {{
    background-color: {BG_CARD};
    alternate-background-color: #1e2338;
    border: 1px solid {BORDER};
    border-radius: 12px;
    padding: 4px;
}}
QTreeWidget::item, QListWidget::item {{ padding: 7px; border-radius: 6px; }}
QTreeWidget::item:selected, QTableWidget::item:selected, QListWidget::item:selected {{
    background: {ACCENT};
    color: white;
}}
QHeaderView::section {{
    background-color: {BG_ELEV};
    color: {TEXT_DIM};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 9px 8px;
    font-weight: 700;
}}
QTableWidget {{ gridline-color: {BORDER}; }}

/* ---------- نوار پیشرفت ---------- */
QProgressBar {{
    background: {BG_ELEV};
    border: none;
    border-radius: 8px;
    height: 16px;
    text-align: center;
    color: white;
    font-weight: 700;
    font-size: 11px;
}}
QProgressBar::chunk {{
    border-radius: 8px;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ACCENT}, stop:1 {ACCENT_2});
}}

/* ---------- تب ---------- */
QTabWidget::pane {{
    border: 1px solid {BORDER};
    border-radius: 12px;
    background: {BG_CARD};
}}
QTabBar::tab {{
    background: transparent;
    color: {TEXT_DIM};
    padding: 9px 18px;
    font-weight: 700;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:selected {{
    color: {ACCENT_2};
    border-bottom: 2px solid {ACCENT_2};
}}

/* ---------- اسکرول‌بار ---------- */
QScrollBar:vertical {{
    background: transparent; width: 9px; margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {BG_ELEV}; border-radius: 4px; min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; }}
QScrollBar::handle:horizontal {{ background: {BG_ELEV}; border-radius: 4px; min-width: 30px; }}

/* ---------- منو و تولتیپ ---------- */
QToolTip {{
    background: {BG_ELEV}; color: {TEXT}; border: 1px solid {ACCENT};
    padding: 6px; border-radius: 6px;
}}
QMenu {{
    background: {BG_ELEV}; border: 1px solid {BORDER}; border-radius: 8px; padding: 4px;
}}
QMenu::item {{ padding: 7px 20px; border-radius: 6px; }}
QMenu::item:selected {{ background: {ACCENT}; color: white; }}

/* ---------- دیالوگ ---------- */
QDialog {{ background-color: {BG}; }}
QGroupBox {{
    border: 1px solid {BORDER}; border-radius: 12px;
    margin-top: 14px; padding: 14px 10px 10px 10px; font-weight: 700;
}}
QGroupBox::title {{
    subcontrol-origin: margin; right: 12px; padding: 0 6px; color: {ACCENT_2};
}}
QStatusBar {{
    background: {BG_CARD}; color: {TEXT_DIM}; border-top: 1px solid {BORDER};
}}
QSplitter::handle {{ background: {BORDER}; width: 2px; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 5px;
    border: 1px solid {BORDER}; background: {BG_ELEV};
}}
QCheckBox::indicator:checked {{
    background: {ACCENT}; border-color: {ACCENT};
    image: url("{_asset_url('check.svg')}");
}}
"""
