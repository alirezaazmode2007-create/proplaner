"""تم‌های رنگی برنامه — پالت پویا، QSS سراسری و پالت برگه پلنر ماهانه.

چند تم آماده (تیره و روشن) دارد؛ با ``set_theme(name)`` مقادیر سراسری مثل
``theme.ACCENT`` به‌روز می‌شوند و ``stylesheet()`` استایل تازه را می‌سازد.
"""
from __future__ import annotations

import sys
from pathlib import Path

DEFAULT_THEME = "violet"

# سازگاری با استورهای قدیمی که مقدار "dark" را ذخیره کرده‌اند
_THEME_ALIASES = {
    "dark": "violet",
    "default": "violet",
}

# پالت هر تم شامل رنگ‌های سراسری برنامه + رنگ‌های برگه پلنر ماهانه است.
THEMES: dict[str, dict] = {
    "violet": {
        "label": "بنفش شبانه",
        "desc": "تم پیش‌فرض تیره با لهجه بنفش و برگه ماهانه سرمه‌ای–فیروزه‌ای",
        "tokens": {
            "ACCENT": "#7c5cff",
            "ACCENT_2": "#00d4aa",
            "ACCENT_DEEP": "#5b3fd6",
            "ACCENT_HOVER": "#8d70ff",
            "ACCENT_HOVER_DEEP": "#6a4de0",
            "BG": "#12141d",
            "BG_CARD": "#1a1e2e",
            "BG_ELEV": "#222740",
            "BG_ELEV_HOVER": "#262c4a",
            "BG_ALT": "#1e2338",
            "BG_SELECTED": "#20263e",
            "BG_TODAY": "#20263e",
            "BORDER": "#2e3450",
            "BORDER_HOVER": "#3d466e",
            "TEXT": "#e8eaf2",
            "TEXT_DIM": "#8b91a8",
            "GREEN": "#2ecc71",
            "ORANGE": "#f59e0b",
            "RED": "#ef4444",
            "BLUE": "#4f8cff",
            "YELLOW": "#fbbf24",
            "PINK": "#e879f9",
            "CHART_NOT_DONE": "#3a4060",
            "PROGRESS_TRACK": "#222740",
            "PHASE_COLORS": [
                "#7c5cff", "#00d4aa", "#4f8cff", "#f59e0b", "#ef4444",
                "#e879f9", "#34d399", "#fbbf24", "#60a5fa", "#f472b6",
            ],
        },
        "monthly": {
            "PAGE_BG": "#f6f8fb",
            "CARD_BG": "#ffffff",
            "NAVY": "#17243a",
            "TEAL": "#1f8a8a",
            "STRIP_BG": "#e8f4f1",
            "ROW_ALT": "#f7fafc",
            "DISABLED_BG": "#f1f5f8",
            "GRID_LINE": "#e2ebf0",
            "INK": "#24324a",
            "INK_SOFT": "#5f7186",
            "MUTED": "#8493a6",
            "PLACEHOLDER": "#9ba9b8",
            "CORAL": "#e58a72",
            "CHECK_TINT": "#d6ecec",
            "LINE": "#e3ecf1",
            "SOFT_SEP": "#edf3f7",
            "BANNER_SUB": "#b9c6d6",
            "DAY_DISABLED": "#b9c7d3",
        },
    },
    "ocean": {
        "label": "آبی اقیانوس",
        "desc": "تم تیره آبی با لهجه آبی–فیروزه‌ای و برگه ماهانه اقیانوسی",
        "tokens": {
            "ACCENT": "#3b82f6",
            "ACCENT_2": "#22d3ee",
            "ACCENT_DEEP": "#2563eb",
            "ACCENT_HOVER": "#60a5fa",
            "ACCENT_HOVER_DEEP": "#3b82f6",
            "BG": "#0b1420",
            "BG_CARD": "#111f32",
            "BG_ELEV": "#192b42",
            "BG_ELEV_HOVER": "#1f3654",
            "BG_ALT": "#16263c",
            "BG_SELECTED": "#1c3350",
            "BG_TODAY": "#1a304c",
            "BORDER": "#243b56",
            "BORDER_HOVER": "#365a80",
            "TEXT": "#e8f1fb",
            "TEXT_DIM": "#8aa2bd",
            "GREEN": "#34d399",
            "ORANGE": "#fbbf24",
            "RED": "#f87171",
            "BLUE": "#60a5fa",
            "YELLOW": "#fcd34d",
            "PINK": "#f472b6",
            "CHART_NOT_DONE": "#334e6b",
            "PROGRESS_TRACK": "#192b42",
            "PHASE_COLORS": [
                "#3b82f6", "#22d3ee", "#60a5fa", "#fbbf24", "#f87171",
                "#f472b6", "#34d399", "#fcd34d", "#818cf8", "#fb923c",
            ],
        },
        "monthly": {
            "PAGE_BG": "#f4f8fc",
            "CARD_BG": "#ffffff",
            "NAVY": "#0f2a4a",
            "TEAL": "#1677a8",
            "STRIP_BG": "#e4f1fa",
            "ROW_ALT": "#f6fafd",
            "DISABLED_BG": "#eef4f9",
            "GRID_LINE": "#dce8f2",
            "INK": "#1d334a",
            "INK_SOFT": "#516c86",
            "MUTED": "#7b93ab",
            "PLACEHOLDER": "#98adc2",
            "CORAL": "#f2a65a",
            "CHECK_TINT": "#d5e9f6",
            "LINE": "#dce9f3",
            "SOFT_SEP": "#eaf2f8",
            "BANNER_SUB": "#b5cee4",
            "DAY_DISABLED": "#adc2d5",
        },
    },
    "emerald": {
        "label": "سبز زمردی",
        "desc": "تم تیره سبز با لهجه زمردی و برگه ماهانه جنگلی",
        "tokens": {
            "ACCENT": "#10b981",
            "ACCENT_2": "#5eead4",
            "ACCENT_DEEP": "#059669",
            "ACCENT_HOVER": "#34d399",
            "ACCENT_HOVER_DEEP": "#0d9468",
            "BG": "#0c1714",
            "BG_CARD": "#12221d",
            "BG_ELEV": "#1a3129",
            "BG_ELEV_HOVER": "#204036",
            "BG_ALT": "#172b24",
            "BG_SELECTED": "#1d3830",
            "BG_TODAY": "#1b352d",
            "BORDER": "#25453a",
            "BORDER_HOVER": "#3a6656",
            "TEXT": "#e6f5ef",
            "TEXT_DIM": "#88a89b",
            "GREEN": "#34d399",
            "ORANGE": "#fbbf24",
            "RED": "#f87171",
            "BLUE": "#60a5fa",
            "YELLOW": "#fde047",
            "PINK": "#f472b6",
            "CHART_NOT_DONE": "#355a4d",
            "PROGRESS_TRACK": "#1a3129",
            "PHASE_COLORS": [
                "#10b981", "#5eead4", "#60a5fa", "#fbbf24", "#f87171",
                "#f472b6", "#34d399", "#fde047", "#2dd4bf", "#fb923c",
            ],
        },
        "monthly": {
            "PAGE_BG": "#f4faf7",
            "CARD_BG": "#ffffff",
            "NAVY": "#14352b",
            "TEAL": "#1e8a62",
            "STRIP_BG": "#e3f4ec",
            "ROW_ALT": "#f6fbf8",
            "DISABLED_BG": "#eef6f2",
            "GRID_LINE": "#dbeae3",
            "INK": "#1f3a30",
            "INK_SOFT": "#537064",
            "MUTED": "#7d968b",
            "PLACEHOLDER": "#99b0a5",
            "CORAL": "#e8a060",
            "CHECK_TINT": "#d1ecdf",
            "LINE": "#dcebe4",
            "SOFT_SEP": "#e8f3ee",
            "BANNER_SUB": "#b7d5c8",
            "DAY_DISABLED": "#a6bdb2",
        },
    },
    "sunset": {
        "label": "مرجانی غروب",
        "desc": "تم تیره گرم با لهجه رز–مرجانی و برگه ماهانه آلبالویی",
        "tokens": {
            "ACCENT": "#f43f5e",
            "ACCENT_2": "#fb923c",
            "ACCENT_DEEP": "#be123c",
            "ACCENT_HOVER": "#fb7185",
            "ACCENT_HOVER_DEEP": "#e11d48",
            "BG": "#1a1115",
            "BG_CARD": "#241820",
            "BG_ELEV": "#301f2b",
            "BG_ELEV_HOVER": "#3a2635",
            "BG_ALT": "#2b1c25",
            "BG_SELECTED": "#382331",
            "BG_TODAY": "#34202d",
            "BORDER": "#452c3c",
            "BORDER_HOVER": "#6b4359",
            "TEXT": "#f9eef2",
            "TEXT_DIM": "#b494a4",
            "GREEN": "#4ade80",
            "ORANGE": "#fb923c",
            "RED": "#fb7185",
            "BLUE": "#7aa2ff",
            "YELLOW": "#fcd34d",
            "PINK": "#f472b6",
            "CHART_NOT_DONE": "#5b3a4d",
            "PROGRESS_TRACK": "#301f2b",
            "PHASE_COLORS": [
                "#f43f5e", "#fb923c", "#7aa2ff", "#fcd34d", "#fb7185",
                "#f472b6", "#4ade80", "#fbbf24", "#c084fc", "#fdba74",
            ],
        },
        "monthly": {
            "PAGE_BG": "#fcf7f6",
            "CARD_BG": "#ffffff",
            "NAVY": "#3a1f2b",
            "TEAL": "#b04668",
            "STRIP_BG": "#fae9ee",
            "ROW_ALT": "#fdf9f8",
            "DISABLED_BG": "#f9f0ef",
            "GRID_LINE": "#efdfe3",
            "INK": "#3b2630",
            "INK_SOFT": "#705461",
            "MUTED": "#9a818d",
            "PLACEHOLDER": "#b6a0aa",
            "CORAL": "#f0a35d",
            "CHECK_TINT": "#f6dbe4",
            "LINE": "#f0dfe5",
            "SOFT_SEP": "#f7ecef",
            "BANNER_SUB": "#e2c3cd",
            "DAY_DISABLED": "#c7b1ba",
        },
    },
    "light": {
        "label": "روز روشن",
        "desc": "تم روشن با پس‌زمینه‌های سفید و لهجه نیلی–فیروزه‌ای",
        "tokens": {
            "ACCENT": "#4f46e5",
            "ACCENT_2": "#0d9488",
            "ACCENT_DEEP": "#4338ca",
            "ACCENT_HOVER": "#6366f1",
            "ACCENT_HOVER_DEEP": "#4f46e5",
            "BG": "#f1f5f9",
            "BG_CARD": "#ffffff",
            "BG_ELEV": "#e8eef6",
            "BG_ELEV_HOVER": "#dde7f3",
            "BG_ALT": "#f7fafc",
            "BG_SELECTED": "#e3edf9",
            "BG_TODAY": "#e8f1fb",
            "BORDER": "#cbd7e6",
            "BORDER_HOVER": "#94a9c4",
            "TEXT": "#18263a",
            "TEXT_DIM": "#5c718a",
            "GREEN": "#15803d",
            "ORANGE": "#c2740f",
            "RED": "#dc2626",
            "BLUE": "#2563eb",
            "YELLOW": "#b45309",
            "PINK": "#c026d3",
            "CHART_NOT_DONE": "#c3d0df",
            "PROGRESS_TRACK": "#dfe8f2",
            "PHASE_COLORS": [
                "#4f46e5", "#0d9488", "#2563eb", "#d97706", "#dc2626",
                "#c026d3", "#15803d", "#b45309", "#0284c7", "#db2777",
            ],
        },
        "monthly": {
            "PAGE_BG": "#f4f7fb",
            "CARD_BG": "#ffffff",
            "NAVY": "#1e2a4a",
            "TEAL": "#0f766e",
            "STRIP_BG": "#e7f4f3",
            "ROW_ALT": "#f7fafc",
            "DISABLED_BG": "#f0f4f8",
            "GRID_LINE": "#dfe9ef",
            "INK": "#1e2f45",
            "INK_SOFT": "#556b82",
            "MUTED": "#7e92a7",
            "PLACEHOLDER": "#98aabd",
            "CORAL": "#e58a72",
            "CHECK_TINT": "#d6ecec",
            "LINE": "#dfe9f0",
            "SOFT_SEP": "#eaf1f6",
            "BANNER_SUB": "#c2cedf",
            "DAY_DISABLED": "#aabccd",
        },
    },
}

FONT_FAMILY = "'Vazirmatn', 'IRANSans', 'Segoe UI', 'Tahoma'"

_active_name = DEFAULT_THEME


def resolve_theme(name: str | None) -> str:
    """نام معتبر تم را برمی‌گرداند؛ مقدار ناشناس/قدیمی به تم پیش‌فرض برمی‌گردد."""
    key = str(name or "").strip().lower()
    key = _THEME_ALIASES.get(key, key)
    return key if key in THEMES else DEFAULT_THEME


def current_theme() -> str:
    return _active_name


def theme_names() -> list[str]:
    return list(THEMES.keys())


def theme_meta(name: str) -> dict:
    return THEMES[resolve_theme(name)]


def theme_label(name: str) -> str:
    return theme_meta(name)["label"]


def monthly_palette(name: str | None = None) -> dict:
    """کپی پالت برگه پلنر ماهانه برای تم فعال (یا تم مشخص‌شده)."""
    return dict(theme_meta(name or _active_name)["monthly"])


def daily_palette(name: str | None = None) -> dict:
    """پالت صفحه پلنر روزانه و تقویم آن (از رنگ‌های تم فعال)."""
    t = theme_meta(name or _active_name)["tokens"]
    accent = t["ACCENT"]
    accent2 = t["ACCENT_2"]
    return {
        "BG": t["BG"],
        "BG_CARD": t["BG_CARD"],
        "BG_ALT": t["BG_ALT"],
        "BG_ELEV": t["BG_ELEV"],
        "ACCENT": accent,
        "ACCENT_2": accent2,
        "ACCENT_HOVER": t["ACCENT_HOVER"],
        "TEXT": t["TEXT"],
        "TEXT_DIM": t["TEXT_DIM"],
        "BORDER": t["BORDER"],
        "BORDER_ACCENT": rgba(accent, 0.62),
        "ACCENT_SOFT": rgba(accent, 0.20),
        "ACCENT_FAINT": rgba(accent, 0.09),
        "ACCENT_2_SOFT": rgba(accent2, 0.16),
        "LINE": rgba(t["TEXT_DIM"], 0.30),
        "RED": t["RED"],
        "GREEN": t["GREEN"],
    }


def rgba(color: str, alpha: float) -> str:
    """تبدیل رنگ HEX به رشته rgba برای QSS/استایل درون‌خطی."""
    h = str(color).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except (ValueError, IndexError):
        r, g, b = 128, 128, 128
    a = max(0, min(255, int(round(float(alpha) * 255))))
    return f"rgba({r}, {g}, {b}, {a})"


def _activate(name: str) -> str:
    """مقادیر سراسری ماژول را با پالت تم داده‌شده هم‌گام می‌کند."""
    global _active_name
    canonical = resolve_theme(name)
    _active_name = canonical
    meta = THEMES[canonical]
    g = globals()
    for key, value in meta["tokens"].items():
        g[key] = list(value) if isinstance(value, list) else value
    monthly = meta["monthly"]
    g["MONTHLY"] = dict(monthly)
    return canonical


def set_theme(name: str) -> str:
    """تم فعال را عوض می‌کند و نام معتبر تم را برمی‌گرداند."""
    return _activate(name)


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


def preview_icon(name: str, size: int = 36):
    """آیکون رنگی پیش‌نمایش تم برای دکمه‌های انتخاب تم در تنظیمات."""
    from PyQt6.QtCore import QPointF, QRectF, Qt
    from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

    meta = theme_meta(name)
    tokens = meta["tokens"]
    monthly = meta["monthly"]
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.setDevicePixelRatio(float(scale))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(QColor(tokens["BG_CARD"]))
    p.setPen(QPen(QColor(tokens["BORDER"]), 1.4))
    p.drawRoundedRect(QRectF(1, 1, size - 2, size - 2), 9, 9)
    p.setPen(Qt.PenStyle.NoPen)
    r = size / 36.0
    p.setBrush(QColor(monthly["TEAL"]))
    p.drawEllipse(QPointF(13.0 * r, 14.0 * r), 6.4 * r, 6.4 * r)
    p.setBrush(QColor(tokens["ACCENT"]))
    p.drawEllipse(QPointF(22.0 * r, 14.0 * r), 6.4 * r, 6.4 * r)
    p.setBrush(QColor(monthly["NAVY"]))
    p.drawEllipse(QPointF(17.5 * r, 22.0 * r), 6.4 * r, 6.4 * r)
    p.end()
    return QIcon(pm)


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
    t = THEMES[_active_name]["tokens"]
    accent = t["ACCENT"]
    accent2 = t["ACCENT_2"]
    accent_deep = t["ACCENT_DEEP"]
    accent_hover = t["ACCENT_HOVER"]
    accent_hover_deep = t["ACCENT_HOVER_DEEP"]
    bg = t["BG"]
    bg_card = t["BG_CARD"]
    bg_elev = t["BG_ELEV"]
    bg_elev_hover = t["BG_ELEV_HOVER"]
    bg_alt = t["BG_ALT"]
    bg_selected = t["BG_SELECTED"]
    border = t["BORDER"]
    border_hover = t["BORDER_HOVER"]
    text = t["TEXT"]
    text_dim = t["TEXT_DIM"]
    green = t["GREEN"]
    orange = t["ORANGE"]
    red = t["RED"]
    chart_not_done = t["CHART_NOT_DONE"]
    progress_track = t["PROGRESS_TRACK"]
    return f"""
* {{
    font-family: {FONT_FAMILY};
    outline: none;
}}
QMainWindow, QWidget {{
    background-color: {bg};
    color: {text};
    font-size: 13px;
}}
QLabel {{ background: transparent; }}
QLabel#h1 {{ font-size: 21px; font-weight: 800; }}
QLabel#h2 {{ font-size: 16px; font-weight: 700; }}
QLabel#dim {{ color: {text_dim}; }}
QLabel#accent {{ color: {accent2}; font-weight: 700; }}

/* ---------- کارت ---------- */
QFrame#card {{
    background-color: {bg_card};
    border: 1px solid {border};
    border-radius: 14px;
}}
QFrame#card:hover {{
    border: 1px solid {border_hover};
}}
QLabel#kpiValue {{
    font-size: 26px; font-weight: 800; color: {accent2}; background: transparent;
}}
QLabel#kpiTitle {{
    font-size: 12px; color: {text_dim}; background: transparent;
}}

/* ---------- نوار کنار ---------- */
QWidget#sidebar {{
    background-color: {bg_card};
    border-left: 1px solid {border};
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
    color: {text_dim};
    font-size: 14px;
    font-weight: 600;
    background: transparent;
}}
QPushButton#navBtn:hover {{
    background: {bg_elev};
    color: {text};
}}
QPushButton#navBtn:checked {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {accent}, stop:1 {accent_deep});
    color: white;
}}

/* ---------- دکمه‌ها ---------- */
QPushButton {{
    background-color: {bg_elev};
    color: {text};
    border: 1px solid {border};
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 600;
}}
QPushButton:hover {{
    border: 1px solid {accent};
    background-color: {bg_elev_hover};
}}
QPushButton:pressed {{ background-color: {bg_card}; }}
QPushButton:disabled {{
    color: {text_dim}; border-color: {border}; background-color: {bg_card};
}}
QPushButton#primary {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {accent}, stop:1 {accent_deep});
    color: white; border: none;
}}
QPushButton#primary:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {accent_hover}, stop:1 {accent_hover_deep});
}}
QPushButton#danger {{
    background: transparent; color: {red}; border: 1px solid {red};
}}
QPushButton#danger:hover {{ background: {rgba(red, 0.12)}; }}
QPushButton#success {{
    background: {rgba(green, 0.15)}; color: {green}; border: 1px solid {green};
}}
/* دکمه‌های فقط-آیکون (ویرایش/حذف/انجام): padding کم تا ایموجی در عرض ثابت بریده نشود */
QPushButton#iconBtn {{ padding: 3px; font-size: 14px; }}
QPushButton#iconBtnDanger {{
    background: transparent; color: {red}; border: 1px solid {red};
    padding: 3px; font-size: 14px;
}}
QPushButton#iconBtnDanger:hover {{ background: {rgba(red, 0.12)}; }}
/* دکمه‌های انتخاب تم در تنظیمات */
QPushButton#themeOption {{
    text-align: right;
    padding: 9px 12px;
    border-radius: 11px;
    background-color: {bg_elev};
    border: 2px solid {border};
    color: {text};
    font-weight: 700;
}}
QPushButton#themeOption:hover {{
    border-color: {accent};
    background-color: {bg_elev_hover};
}}
QPushButton#themeOption:checked {{
    border: 2px solid {accent};
    background-color: {bg_selected};
    color: {text};
}}
QPushButton#themeOption:checked:hover {{
    border-color: {accent_hover};
    background-color: {bg_selected};
}}

/* ---------- ورودی‌ها ---------- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {{
    background-color: {bg_elev};
    border: 1px solid {border};
    border-radius: 9px;
    padding: 7px 10px;
    color: {text};
    selection-background-color: {accent};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
    border: 1px solid {accent};
}}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{
    image: url("{_asset_url('arrow-down.svg')}");
    width: 10px; height: 6px;
}}
QComboBox QAbstractItemView {{
    background-color: {bg_elev};
    color: {text};
    border: 1px solid {border};
    selection-background-color: {accent};
    selection-color: white;
}}

/* ---------- جدول و درخت ---------- */
QTreeWidget, QTableWidget, QListWidget {{
    background-color: {bg_card};
    alternate-background-color: {bg_alt};
    color: {text};
    border: 1px solid {border};
    border-radius: 12px;
    padding: 4px;
}}
QTreeWidget::item, QListWidget::item {{ padding: 7px; border-radius: 6px; }}
QTreeWidget::item:selected, QTableWidget::item:selected, QListWidget::item:selected {{
    background: {accent};
    color: white;
}}
QHeaderView::section {{
    background-color: {bg_elev};
    color: {text_dim};
    border: none;
    border-bottom: 1px solid {border};
    padding: 9px 8px;
    font-weight: 700;
}}
QTableWidget {{ gridline-color: {border}; }}

/* ---------- نوار پیشرفت ---------- */
QProgressBar {{
    background: {progress_track};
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
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {accent}, stop:1 {accent2});
}}

/* ---------- تب ---------- */
QTabWidget::pane {{
    border: 1px solid {border};
    border-radius: 12px;
    background: {bg_card};
}}
QTabBar::tab {{
    background: transparent;
    color: {text_dim};
    padding: 9px 18px;
    font-weight: 700;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:selected {{
    color: {accent2};
    border-bottom: 2px solid {accent2};
}}

/* ---------- اسکرول‌بار ---------- */
QScrollBar:vertical {{
    background: transparent; width: 9px; margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {bg_elev}; border-radius: 4px; min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: {accent}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; }}
QScrollBar::handle:horizontal {{ background: {bg_elev}; border-radius: 4px; min-width: 30px; }}

/* ---------- منو و تولتیپ ---------- */
QToolTip {{
    background: {bg_elev}; color: {text}; border: 1px solid {accent};
    padding: 6px; border-radius: 6px;
}}
QMenu {{
    background: {bg_elev}; color: {text}; border: 1px solid {border}; border-radius: 8px; padding: 4px;
}}
QMenu::item {{ padding: 7px 20px; border-radius: 6px; }}
QMenu::item:selected {{ background: {accent}; color: white; }}

/* ---------- دیالوگ ---------- */
QDialog {{ background-color: {bg}; }}
QGroupBox {{
    border: 1px solid {border}; border-radius: 12px;
    margin-top: 14px; padding: 14px 10px 10px 10px; font-weight: 700;
}}
QGroupBox::title {{
    subcontrol-origin: margin; right: 12px; padding: 0 6px; color: {accent2};
}}
QStatusBar {{
    background: {bg_card}; color: {text_dim}; border-top: 1px solid {border};
}}
QSplitter::handle {{ background: {border}; width: 2px; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 5px;
    border: 1px solid {border}; background: {bg_elev};
}}
QCheckBox::indicator:checked {{
    background: {accent}; border-color: {accent};
    image: url("{_asset_url('check.svg')}");
}}
"""


# مقداردهی اولیه پالت فعال در زمان import شدن ماژول
_activate(DEFAULT_THEME)
