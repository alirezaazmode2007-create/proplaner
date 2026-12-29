"""صفحه پلنر ماهانه — طراحی مدرن با بنر سرمه‌ای/فیروزه‌ای، جدول روزها، اولویت‌ها، یادداشت و عادت‌ساز."""
from __future__ import annotations

import datetime as _dt
import os

from PyQt6.QtCore import (
    QEvent, QMarginsF, QPoint, QPointF, QRectF, QStandardPaths, Qt, QTimer, pyqtSignal,
)
from PyQt6.QtGui import (
    QColor, QFont, QFontMetrics, QPageLayout, QPageSize, QPainter, QPainterPath,
    QPalette, QPdfWriter, QPen,
)
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from ..core import jalali, models
from . import theme

# هندسه مشترک جدول و پنل اولویت‌ها
GRID_HEADER_H = 54          # نوار عنوان رنگی (۳۰) + نوار شماره روزها (۲۴)
DAY_STRIP_H = 24
TITLE_BAR_H = GRID_HEADER_H - DAY_STRIP_H
MIN_ROW_H = 30
BOTTOM_HEADER_H = 26
BOTTOM_CARD_H = 134
PRIORITY_PANEL_W = 224
CARD_GAP = 12
CARD_RADIUS = 12
BANNER_H = 58
BANNER_SIDE_W = 246

# رنگ‌های برگه پلنر ماهانه از تم فعال گرفته می‌شوند (theme.monthly_palette)


def _sheet_qss() -> str:
    """سبک‌دهی برگه و فرزندانش بر اساس پالت تم فعال."""
    p = theme.monthly_palette()
    teal = p["TEAL"]
    red = theme.RED
    return f"""
QFrame#monthlySheet {{
    background-color: {p['PAGE_BG']};
    border: none;
    border-radius: 16px;
}}
QFrame#monthlySheet QWidget {{ background-color: transparent; }}
QFrame#monthlySheet QFrame {{ background: transparent; border: none; }}
QFrame#monthlySheet QLabel {{ background: transparent; color: {p['INK']}; }}

/* ---------- بنر بالا ---------- */
QFrame#monthlySheet QFrame#monthlyBanner {{
    background-color: {p['NAVY']};
    border-radius: 14px;
}}
QFrame#monthlySheet QLabel#bannerTitle {{
    color: #ffffff; font-size: 18px; font-weight: 900;
    background: transparent;
}}
QFrame#monthlySheet QLabel#bannerSubtitle {{
    color: {p['BANNER_SUB']}; font-size: 10px; font-weight: 500;
    background: transparent;
}}
QFrame#monthlySheet QLabel#coralDot {{
    background-color: {p['CORAL']};
    border-radius: 5px;
}}
QFrame#monthlySheet QLabel#bannerMonth {{
    color: #ffffff; font-size: 12px; font-weight: 800;
    background: transparent;
}}
QFrame#monthlySheet QPushButton#bannerIconBtn {{
    background-color: {theme.rgba('#ffffff', 0.07)};
    color: #eaf0f6;
    border: 1px solid {theme.rgba('#ffffff', 0.18)};
    border-radius: 7px;
    padding: 0px;
    font-size: 10px;
    font-weight: 800;
}}
QFrame#monthlySheet QPushButton#bannerIconBtn:hover {{
    background-color: {theme.rgba('#ffffff', 0.16)};
    border-color: {theme.rgba('#ffffff', 0.35)};
}}
QFrame#monthlySheet QPushButton#bannerIconBtn:pressed {{
    background-color: {theme.rgba('#ffffff', 0.24)};
}}
QFrame#monthlySheet QPushButton#bannerBtn {{
    background-color: {theme.rgba('#ffffff', 0.07)};
    color: #eaf0f6;
    border: 1px solid {theme.rgba('#ffffff', 0.18)};
    border-radius: 7px;
    padding: 0 4px;
    font-size: 10px;
    font-weight: 700;
}}
QFrame#monthlySheet QPushButton#bannerBtn:hover {{
    background-color: {theme.rgba('#ffffff', 0.16)};
    border-color: {theme.rgba('#ffffff', 0.35)};
}}
QFrame#monthlySheet QPushButton#bannerBtn:pressed {{
    background-color: {theme.rgba('#ffffff', 0.24)};
}}

/* ---------- سربرگ‌های رنگی کارت‌ها ---------- */
QFrame#monthlySheet QFrame#navyTitleBar {{
    background-color: {p['NAVY']};
    border-top-left-radius: {CARD_RADIUS}px;
    border-top-right-radius: {CARD_RADIUS}px;
}}
QFrame#monthlySheet QFrame#tealTitleBar {{
    background-color: {p['TEAL']};
    border-top-left-radius: {CARD_RADIUS}px;
    border-top-right-radius: {CARD_RADIUS}px;
}}
QFrame#monthlySheet QFrame#prioritySpacer {{
    background-color: {p['CARD_BG']};
    border-bottom: 1px solid {p['SOFT_SEP']};
}}
QFrame#monthlySheet QFrame#priorityPanel {{
    background-color: {p['CARD_BG']};
    border-bottom-left-radius: {CARD_RADIUS}px;
    border-bottom-right-radius: {CARD_RADIUS}px;
}}
QFrame#monthlySheet QFrame#cardBody {{
    background-color: {p['CARD_BG']};
    border-bottom-left-radius: {CARD_RADIUS}px;
    border-bottom-right-radius: {CARD_RADIUS}px;
}}
QFrame#monthlySheet QLabel#panelTitleLight {{
    color: #ffffff; font-size: 11px; font-weight: 800;
    background: transparent;
}}
QFrame#monthlySheet QLabel#panelTitleLightSmall {{
    color: #ffffff; font-size: 10px; font-weight: 800;
    background: transparent;
}}
QFrame#monthlySheet QPushButton#addPriorityBtn {{
    background-color: {theme.rgba('#ffffff', 0.08)};
    color: #ffffff;
    border: 1px solid {theme.rgba('#ffffff', 0.28)};
    border-radius: 6px;
    padding: 0px;
    font-size: 14px;
    font-weight: 900;
}}
QFrame#monthlySheet QPushButton#addPriorityBtn:hover {{
    background-color: {theme.rgba('#ffffff', 0.20)};
}}
QFrame#monthlySheet QPushButton#addPriorityBtn:pressed {{
    background-color: {theme.rgba('#ffffff', 0.28)};
}}
QFrame#monthlySheet QPushButton#addPriorityBtn:disabled {{
    color: {theme.rgba('#ffffff', 0.35)};
    border-color: {theme.rgba('#ffffff', 0.12)};
}}

/* ---------- ردیف‌های اولویت ---------- */
QFrame#monthlySheet QFrame#priorityRow {{
    background: transparent;
    border: none;
    border-bottom: 1px solid {p['SOFT_SEP']};
}}
QFrame#monthlySheet QLabel#priorityNum {{
    color: {teal};
    border: 1.5px solid {teal};
    border-radius: 9px;
    font-size: 9px;
    font-weight: 800;
    padding: 0px;
    background: transparent;
}}
QFrame#monthlySheet QLineEdit {{
    background: transparent;
    border: none;
    border-radius: 0px;
    padding: 0px 2px;
    color: {p['INK']};
    font-size: 11px;
    font-weight: 600;
    selection-background-color: {teal};
    selection-color: #ffffff;
}}
QFrame#monthlySheet QLineEdit:focus {{
    background-color: {theme.rgba(teal, 0.05)};
}}
QFrame#monthlySheet QLineEdit#noteLine {{
    border: none;
    border-bottom: 1px solid {p['LINE']};
    border-radius: 0px;
    padding: 0px 2px;
    font-weight: 500;
}}
QFrame#monthlySheet QLineEdit#noteLine:focus {{
    border-bottom: 1px solid {teal};
    background-color: {theme.rgba(teal, 0.04)};
}}
QFrame#monthlySheet QLabel#monthPrefix {{
    color: {p['MUTED']}; font-size: 10px;
}}
QFrame#monthlySheet QLabel#monthValue {{
    color: {p['INK_SOFT']}; font-size: 10px; font-weight: 700;
}}
QFrame#monthlySheet QPushButton#removePriorityBtn {{
    background: transparent;
    color: {p['MUTED']};
    border: none;
    border-radius: 5px;
    padding: 0px;
    font-size: 10px;
    font-weight: 800;
}}
QFrame#monthlySheet QPushButton#removePriorityBtn:hover {{
    background-color: {theme.rgba(red, 0.14)};
    color: {red};
}}

/* ---------- چک‌باکس عادت‌ها ---------- */
QFrame#monthlySheet QCheckBox {{ background: transparent; spacing: 0px; }}
QFrame#monthlySheet QCheckBox::indicator {{
    width: 13px; height: 13px; border-radius: 3px;
    border: 1.5px solid {teal}; background: #ffffff;
}}
QFrame#monthlySheet QCheckBox::indicator:hover {{
    background-color: {theme.rgba(teal, 0.10)};
}}
QFrame#monthlySheet QCheckBox::indicator:checked {{
    background-color: {teal}; border-color: {teal};
    image: url("{theme.asset_url('check.svg')}");
}}

/* ---------- اسکرول ناحیه جدول/اولویت‌ها ---------- */
QFrame#monthlySheet QScrollArea#boardScroll {{
    background: transparent; border: none;
}}
QFrame#monthlySheet QScrollArea#boardScroll > QWidget > QWidget {{
    background: transparent;
}}
QFrame#monthlySheet QScrollBar:vertical {{
    background: transparent; width: 7px; margin: 0px;
}}
QFrame#monthlySheet QScrollBar::handle:vertical {{
    background: {p['DAY_DISABLED']}; border-radius: 3px; min-height: 28px;
}}
QFrame#monthlySheet QScrollBar::handle:vertical:hover {{
    background: {teal};
}}
QFrame#monthlySheet QScrollBar::add-line:vertical,
QFrame#monthlySheet QScrollBar::sub-line:vertical {{ height: 0px; }}
"""


class MonthGrid(QWidget):
    """جدول ۳۱ ستونی پلنر ماهانه — روز ۱ در راست‌ترین ستون (RTL).

    هر ردیف به اولویت هم‌شماره‌اش در پنل «اولویت‌های ماه» مربوط است؛ کلیک روی
    هر خانه علامت انجام آن اولویت در آن روز را روشن/خاموش می‌کند. با
    ``with_header=False`` فقط بدنه ردیف‌ها رسم می‌شود و نوار روزها در ویجت ثابت
    جداگانه (MonthGridHeader) قرار می‌گیرد تا هنگام اسکرول همیشه دیده شود.
    """

    cell_clicked = pyqtSignal(int, int)  # (row, day)

    def __init__(self, rows: int = models.MONTHLY_ROWS, cols: int = models.MONTHLY_DAYS,
                 parent=None, with_header: bool = True):
        super().__init__(parent)
        self.rows = rows
        self.cols = cols
        self.with_header = bool(with_header)
        self.plan: models.MonthlyPlan | None = None
        self.days_in_month = cols
        self.today_day: int | None = None
        self._hover: tuple[int, int] | None = None
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(300, 210)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    # ------------------------------------------------------------ داده

    def set_month_data(self, plan: models.MonthlyPlan | None, days_in_month: int,
                       today_day: int | None = None):
        self.plan = plan
        self.rows = max(1, plan.rows) if plan is not None else models.MONTHLY_ROWS
        self.days_in_month = max(0, min(self.cols, int(days_in_month)))
        self.today_day = (today_day if today_day and 1 <= today_day <= self.days_in_month
                          else None)
        self._hover = None
        self.update()

    # ------------------------------------------------------------ هندسه (RTL)

    def _metrics(self) -> tuple[float, float, float, float, float]:
        w = float(max(1, self.width()))
        h = float(max(1, self.height()))
        header_h = float(GRID_HEADER_H) if self.with_header else 0.0
        body_h = max(1.0, h - header_h)
        return w, h, header_h, w / self.cols, body_h / self.rows

    def _cell_rect(self, row: int, day: int) -> QRectF:
        """مستطیل خانه (ردیف ۰..rows-1، روز ۱..۳۱)؛ ستون روز ۱ راست‌ترین است."""
        w, _h, header_h, cell_w, cell_h = self._metrics()
        return QRectF(w - day * cell_w, header_h + row * cell_h, cell_w, cell_h)

    def _cell_at(self, pos) -> tuple[int, int] | None:
        w, h, header_h, cell_w, cell_h = self._metrics()
        x, y = float(pos.x()), float(pos.y())
        if x < 0 or y < header_h or x >= w or y >= h:
            return None
        day = min(self.cols, max(1, int((w - x) / cell_w) + 1))
        row = int((y - header_h) / cell_h)
        if not (0 <= row < self.rows and 1 <= day <= self.cols):
            return None
        if day > self.days_in_month:
            return None
        return row, day

    # ------------------------------------------------------------ رسم

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p = theme.monthly_palette()
        w, h, header_h, cell_w, cell_h = self._metrics()

        # برش گوشه‌های پایین کارت
        clip = QPainterPath()
        r = float(CARD_RADIUS)
        clip.moveTo(0, 0)
        clip.lineTo(w, 0)
        clip.lineTo(w, max(0.0, h - r))
        clip.quadTo(w, h, w - r, h)
        clip.lineTo(r, h)
        clip.quadTo(0, h, 0, max(0.0, h - r))
        clip.closeSubpath()
        painter.setClipPath(clip)

        painter.fillRect(QRectF(0, 0, w, h), QColor(p["CARD_BG"]))

        # ستون روزهای خارج از ماه (مثلاً ۳۱ در ماه ۳۰ روزه)
        for day in range(self.days_in_month + 1, self.cols + 1):
            painter.fillRect(QRectF(w - day * cell_w, 0, cell_w, h),
                             QColor(p["DISABLED_BG"]))

        # سایه یک‌درمیان ردیف‌ها (ردیف‌های فرد)
        for row in range(1, self.rows, 2):
            painter.fillRect(QRectF(0, header_h + row * cell_h, w, cell_h),
                             QColor(p["ROW_ALT"]))

        # خانه‌های علامت‌خورده
        if self.plan is not None:
            for row in range(self.rows):
                for day in range(1, self.days_in_month + 1):
                    if self.plan.is_marked(row, day):
                        painter.fillRect(self._cell_rect(row, day).adjusted(0.5, 0.5, -0.5, -0.5),
                                         QColor(p["CHECK_TINT"]))

        # هایلایت خانه زیر موس
        if self._hover is not None:
            row, day = self._hover
            hover_color = QColor(p["TEAL"])
            hover_color.setAlpha(32)
            painter.fillRect(self._cell_rect(row, day).adjusted(0.5, 0.5, -0.5, -0.5),
                             hover_color)

        # خطوط شبکه روشن
        line_pen = QPen(QColor(p["GRID_LINE"]))
        line_pen.setWidthF(0.8)
        painter.setPen(line_pen)
        for i in range(self.cols + 1):
            x = w - i * cell_w
            painter.drawLine(QPointF(x, 0), QPointF(x, h))
        if self.with_header:
            painter.drawLine(QPointF(0, header_h), QPointF(w, header_h))
        for row in range(1, self.rows):
            y = header_h + row * cell_h
            painter.drawLine(QPointF(0, y), QPointF(w, y))

        # تیک خانه‌های علامت‌خورده
        if self.plan is not None:
            check_pen = QPen(QColor(p["TEAL"]), 1.8, Qt.PenStyle.SolidLine,
                             Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(check_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for row in range(self.rows):
                for day in range(1, self.days_in_month + 1):
                    if not self.plan.is_marked(row, day):
                        continue
                    cell = self._cell_rect(row, day)
                    cx, cy = cell.center().x(), cell.center().y()
                    s = min(cell.width(), cell.height()) * 0.27
                    path = QPainterPath(QPointF(cx - s, cy))
                    path.lineTo(cx - s * 0.25, cy + s * 0.75)
                    path.lineTo(cx + s, cy - s * 0.7)
                    painter.drawPath(path)
        painter.end()

    # ------------------------------------------------------------ تعامل

    def mouseMoveEvent(self, event):
        cell = self._cell_at(event.position())
        if cell != self._hover:
            self._hover = cell
            if cell is None:
                self.setToolTip("")
            else:
                row, day = cell
                self.setToolTip(
                    f"اولویت {jalali.to_persian_digits(row + 1)} — "
                    f"روز {jalali.to_persian_digits(day)}")
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        if self._hover is not None:
            self._hover = None
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            cell = self._cell_at(event.position())
            if cell is not None:
                self.cell_clicked.emit(cell[0], cell[1])
                event.accept()
                return
        super().mousePressEvent(event)


class MonthGridHeader(QWidget):
    """نوار ثابت سربرگ جدول: نوار عنوان فیروزه‌ای + نوار شماره روزها."""

    def __init__(self, cols: int = models.MONTHLY_DAYS, parent=None):
        super().__init__(parent)
        self.cols = cols
        self.days_in_month = cols
        self.today_day: int | None = None
        self.title = "کارها و پیگیری روزانه"
        self.setFixedHeight(GRID_HEADER_H)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_month_data(self, days_in_month: int, today_day: int | None = None):
        self.days_in_month = max(0, min(self.cols, int(days_in_month)))
        self.today_day = (today_day if today_day and 1 <= today_day <= self.days_in_month
                          else None)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p = theme.monthly_palette()
        w = float(max(1, self.width()))

        # نوار عنوان فیروزه‌ای با گوشه‌های بالایی گرد
        bar = QPainterPath()
        r = float(CARD_RADIUS)
        bar.moveTo(0, float(TITLE_BAR_H))
        bar.lineTo(0, r)
        bar.quadTo(0, 0, r, 0)
        bar.lineTo(max(r, w - r), 0)
        bar.quadTo(w, 0, w, r)
        bar.lineTo(w, float(TITLE_BAR_H))
        bar.closeSubpath()
        painter.fillPath(bar, QColor(p["TEAL"]))

        # عنوان نوار (راست‌چین)
        title_font = QFont(self.font())
        title_font.setBold(True)
        title_font.setPixelSize(12)
        painter.setFont(title_font)
        painter.setPen(QColor("#ffffff"))
        fm = QFontMetrics(title_font)
        tx = w - 12.0 - fm.horizontalAdvance(self.title)
        ty = (TITLE_BAR_H - fm.height()) / 2.0 + fm.ascent()
        painter.drawText(QPointF(max(4.0, tx), ty), self.title)

        # نوار شماره روزها
        strip_top = float(TITLE_BAR_H)
        painter.fillRect(QRectF(0, strip_top, w, float(DAY_STRIP_H)), QColor(p["STRIP_BG"]))
        painter.setPen(QPen(QColor(p["SOFT_SEP"]), 1.0))
        painter.drawLine(QPointF(0, strip_top + DAY_STRIP_H - 0.5),
                         QPointF(w, strip_top + DAY_STRIP_H - 0.5))

        cell_w = w / self.cols
        header_font = QFont(self.font())
        header_font.setBold(True)
        header_font.setPixelSize(max(9, min(11, int(cell_w * 0.46))))
        painter.setFont(header_font)
        for day in range(1, self.cols + 1):
            num_rect = QRectF(w - day * cell_w, strip_top, cell_w, DAY_STRIP_H)
            disabled = day > self.days_in_month
            if self.today_day == day and not disabled:
                pill = num_rect.adjusted(2.5, 4.0, -2.5, -4.0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(p["TEAL"]))
                painter.drawRoundedRect(pill, 7, 7)
                painter.setPen(QColor("#ffffff"))
            else:
                painter.setPen(QColor(p["DAY_DISABLED"]) if disabled else QColor(p["INK"]))
            painter.drawText(num_rect, Qt.AlignmentFlag.AlignCenter,
                             jalali.to_persian_digits(day))
        painter.end()


class MonthlyPlanPage(QWidget):
    """پلنر ماهانه با طراحی بازطراحی‌شده: بنر بالا، جدول روزها، اولویت‌ها، یادداشت‌ها و عادت‌ساز."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        today = _dt.date.today()
        self.view_jy, self.view_jm, _ = jalali.date_to_jalali(today)
        self.plan: models.MonthlyPlan | None = None
        self._persisted = False
        self._pending_widget_sync = True
        self._loading = False
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(self.flush_pending)
        self._build()
        self.refresh()
        QTimer.singleShot(0, self._align_board_header)

    # ------------------------------------------------------------ UI

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(0)

        # ---- برگه روشن پلنر ماهانه
        self.sheet = QFrame()
        self.sheet.setObjectName("monthlySheet")
        self.sheet.setStyleSheet(_sheet_qss())
        self.sheet.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        pal = self.sheet.palette()
        placeholder = QColor(theme.monthly_palette()["PLACEHOLDER"])
        pal.setColor(QPalette.ColorRole.PlaceholderText, placeholder)
        self.sheet.setPalette(pal)
        self.sheet.setAccessibleName("پلنر ماهانه")
        sheet_lay = QVBoxLayout(self.sheet)
        sheet_lay.setContentsMargins(16, 12, 16, 12)
        sheet_lay.setSpacing(10)

        # ---- بنر بالا: عنوان وسط + ناوبری ماه/امروز/PDF + نقطه مرجانی
        self.banner = QFrame()
        self.banner.setObjectName("monthlyBanner")
        self.banner.setFixedHeight(BANNER_H)
        banner_lay = QHBoxLayout(self.banner)
        banner_lay.setContentsMargins(10, 0, 12, 0)
        banner_lay.setSpacing(8)

        # سمت راست بصری (در RTL اولین آیتم): نقطه مرجانی
        right_cluster = QWidget()
        right_cluster.setFixedWidth(BANNER_SIDE_W)
        rc_lay = QHBoxLayout(right_cluster)
        rc_lay.setContentsMargins(0, 0, 0, 0)
        rc_lay.setSpacing(0)
        self.coral_dot = QLabel()
        self.coral_dot.setObjectName("coralDot")
        self.coral_dot.setFixedSize(10, 10)
        rc_lay.addWidget(self.coral_dot, 0, Qt.AlignmentFlag.AlignVCenter)
        rc_lay.addStretch(1)
        banner_lay.addWidget(right_cluster)

        # وسط: عنوان و زیرعنوان
        center_box = QWidget()
        center_lay = QVBoxLayout(center_box)
        center_lay.setContentsMargins(0, 0, 0, 0)
        center_lay.setSpacing(1)
        center_lay.addStretch(1)
        self.title_label = QLabel("پلنر ماهانه")
        self.title_label.setObjectName("bannerTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.banner_subtitle = QLabel("برنامه‌ریزی، پیگیری و پیشرفت")
        self.banner_subtitle.setObjectName("bannerSubtitle")
        self.banner_subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center_lay.addWidget(self.title_label)
        center_lay.addWidget(self.banner_subtitle)
        center_lay.addStretch(1)
        banner_lay.addWidget(center_box, 1)

        # سمت چپ بصری: ناوبری ماه + امروز + خروجی PDF
        left_cluster = QWidget()
        left_cluster.setFixedWidth(BANNER_SIDE_W)
        lc_lay = QHBoxLayout(left_cluster)
        lc_lay.setContentsMargins(0, 0, 0, 0)
        lc_lay.setSpacing(4)

        self.btn_prev = QPushButton("▶")
        self.btn_prev.setObjectName("bannerIconBtn")
        self.btn_prev.setFixedSize(24, 26)
        self.btn_prev.setToolTip("ماه قبل")
        self.btn_prev.setAccessibleName("ماه قبل")
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.clicked.connect(lambda: self.change_month(-1))

        self.month_label = QLabel()
        self.month_label.setObjectName("bannerMonth")
        self.month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.month_label.setFixedSize(78, 26)

        self.btn_next = QPushButton("◀")
        self.btn_next.setObjectName("bannerIconBtn")
        self.btn_next.setFixedSize(24, 26)
        self.btn_next.setToolTip("ماه بعد")
        self.btn_next.setAccessibleName("ماه بعد")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.clicked.connect(lambda: self.change_month(1))

        self.btn_today = QPushButton("امروز")
        self.btn_today.setObjectName("bannerBtn")
        self.btn_today.setFixedSize(42, 26)
        self.btn_today.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_today.clicked.connect(self.go_today)

        self.btn_pdf = QPushButton("🖨 PDF")
        self.btn_pdf.setObjectName("bannerBtn")
        self.btn_pdf.setFixedSize(60, 26)
        self.btn_pdf.setToolTip("ذخیره برگه پلنر ماهانه به‌صورت PDF (A4 افقی)")
        self.btn_pdf.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pdf.clicked.connect(self.export_pdf_dialog)

        # در چیدمان RTL اولین آیتم سمت راست قرار می‌گیرد
        lc_lay.addWidget(self.btn_prev)
        lc_lay.addWidget(self.month_label)
        lc_lay.addWidget(self.btn_next)
        lc_lay.addWidget(self.btn_today)
        lc_lay.addWidget(self.btn_pdf)
        banner_lay.addWidget(left_cluster)

        sheet_lay.addWidget(self.banner)

        # ---- ردیف میانی: جدول روزها (چپ) + اولویت‌های ماه (راست)
        # سربرگ‌ها ثابت‌اند و ردیف‌های هر دو پنل داخل یک QScrollArea مشترک
        # اسکرول می‌شوند تا با افزودن ردیف بیشتر از ۱۰، هم‌تراز و هم‌زمان حرکت کنند.
        self.middle_board = QWidget()
        board_lay = QVBoxLayout(self.middle_board)
        board_lay.setContentsMargins(0, 0, 0, 0)
        board_lay.setSpacing(0)

        self.board_header_wrap = QWidget()
        self.board_header_wrap.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        board_head_lay = QHBoxLayout(self.board_header_wrap)
        board_head_lay.setContentsMargins(0, 0, 0, 0)
        board_head_lay.setSpacing(CARD_GAP)

        # سربرگ پنل «اولویت‌های ماه»: نوار سرمه‌ای + فاصله هم‌ارتفاع نوار روزها
        self.priority_header = QFrame()
        self.priority_header.setObjectName("priorityHeaderWrap")
        self.priority_header.setFixedWidth(PRIORITY_PANEL_W)
        self.priority_header.setFixedHeight(GRID_HEADER_H)
        ph_lay = QVBoxLayout(self.priority_header)
        ph_lay.setContentsMargins(0, 0, 0, 0)
        ph_lay.setSpacing(0)

        priority_title_bar = QFrame()
        priority_title_bar.setObjectName("navyTitleBar")
        priority_title_bar.setFixedHeight(TITLE_BAR_H)
        ptb_lay = QHBoxLayout(priority_title_bar)
        ptb_lay.setContentsMargins(10, 0, 8, 0)
        ptb_lay.setSpacing(4)
        p_title = QLabel("اولویت‌های ماه")
        p_title.setObjectName("panelTitleLight")
        p_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.priority_title_label = p_title
        self.btn_add_priority = QPushButton("+")
        self.btn_add_priority.setObjectName("addPriorityBtn")
        self.btn_add_priority.setFixedSize(20, 20)
        self.btn_add_priority.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_priority.setToolTip("افزودن مورد جدید به اولویت‌های ماه")
        self.btn_add_priority.setAccessibleName("افزودن مورد جدید")
        self.btn_add_priority.clicked.connect(self.add_priority)
        ptb_lay.addWidget(p_title, 1)
        ptb_lay.addWidget(self.btn_add_priority, 0, Qt.AlignmentFlag.AlignVCenter)
        ph_lay.addWidget(priority_title_bar)

        priority_spacer = QFrame()
        priority_spacer.setObjectName("prioritySpacer")
        priority_spacer.setFixedHeight(DAY_STRIP_H)
        ph_lay.addWidget(priority_spacer)
        board_head_lay.addWidget(self.priority_header)

        # سربرگ جدول: نوار عنوان فیروزه‌ای + شماره روزها
        self.grid_header = MonthGridHeader(models.MONTHLY_DAYS)
        board_head_lay.addWidget(self.grid_header, 1)
        board_lay.addWidget(self.board_header_wrap)

        self.middle_scroll = QScrollArea()
        self.middle_scroll.setObjectName("boardScroll")
        self.middle_scroll.setWidgetResizable(True)
        self.middle_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.middle_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.middle_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.middle_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.middle_scroll.setMinimumHeight(models.MONTHLY_ROWS * MIN_ROW_H)

        self.middle_inner = QWidget()
        self.middle_inner.setObjectName("boardInner")
        middle = QHBoxLayout(self.middle_inner)
        middle.setContentsMargins(0, 0, 0, 0)
        middle.setSpacing(CARD_GAP)

        self.priority_panel = QFrame()
        self.priority_panel.setObjectName("priorityPanel")
        self.priority_panel.setFixedWidth(PRIORITY_PANEL_W)
        self.priority_panel.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        p_lay = QVBoxLayout(self.priority_panel)
        p_lay.setContentsMargins(8, 0, 8, 0)
        p_lay.setSpacing(0)

        self.priority_rows_box = QWidget()
        self.priority_rows_layout = QVBoxLayout(self.priority_rows_box)
        self.priority_rows_layout.setContentsMargins(0, 0, 0, 0)
        self.priority_rows_layout.setSpacing(0)
        p_lay.addWidget(self.priority_rows_box, 1)

        self.priority_rows: list[QWidget] = []
        self.priority_fields: list[QLineEdit] = []
        self.priority_num_labels: list[QLabel] = []
        self.priority_remove_btns: list[QPushButton | None] = []
        middle.addWidget(self.priority_panel)

        self.grid = MonthGrid(models.MONTHLY_ROWS, models.MONTHLY_DAYS, with_header=False)
        self.grid.cell_clicked.connect(self._on_cell_clicked)
        middle.addWidget(self.grid, 1)
        self.middle_scroll.setWidget(self.middle_inner)
        board_lay.addWidget(self.middle_scroll, 1)
        sheet_lay.addWidget(self.middle_board, 1)

        self.middle_scroll.viewport().installEventFilter(self)
        self.middle_scroll.verticalScrollBar().rangeChanged.connect(self._align_board_header)

        # ---- ردیف پایین: عادت‌ساز ماهانه (راست) + یادداشت‌ها و ایده‌ها (چپ)
        bottom = QHBoxLayout()
        bottom.setSpacing(CARD_GAP)

        self.habit_panel = QFrame()
        self.habit_panel.setObjectName("habitCard")
        self.habit_panel.setFixedWidth(PRIORITY_PANEL_W)
        self.habit_panel.setFixedHeight(BOTTOM_CARD_H)
        h_lay = QVBoxLayout(self.habit_panel)
        h_lay.setContentsMargins(0, 0, 0, 0)
        h_lay.setSpacing(0)

        habit_header = QFrame()
        habit_header.setObjectName("navyTitleBar")
        habit_header.setFixedHeight(BOTTOM_HEADER_H)
        hh_lay = QHBoxLayout(habit_header)
        hh_lay.setContentsMargins(10, 0, 10, 0)
        hh_lay.setSpacing(0)
        h_title = QLabel("عادت‌ساز ماهانه")
        h_title.setObjectName("panelTitleLightSmall")
        h_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.habits_title_label = h_title
        hh_lay.addWidget(h_title)
        h_lay.addWidget(habit_header)

        habit_body = QFrame()
        habit_body.setObjectName("cardBody")
        h_lay.addWidget(habit_body, 1)
        hb_lay = QVBoxLayout(habit_body)
        hb_lay.setContentsMargins(8, 5, 8, 5)
        hb_lay.setSpacing(0)
        habit_grid = QGridLayout()
        habit_grid.setContentsMargins(0, 0, 0, 0)
        habit_grid.setHorizontalSpacing(8)
        habit_grid.setVerticalSpacing(2)
        habit_grid.setColumnStretch(0, 1)
        habit_grid.setColumnStretch(1, 1)
        self.habit_checks: list[QCheckBox] = []
        self.habit_edits: list[QLineEdit] = []
        for idx in range(models.MONTHLY_HABITS):
            cell = QWidget()
            c_lay = QHBoxLayout(cell)
            c_lay.setContentsMargins(0, 0, 0, 0)
            c_lay.setSpacing(4)
            edit = QLineEdit()
            edit.setFixedHeight(16)
            edit.setMaxLength(40)
            edit.setPlaceholderText("عادت…")
            edit.setToolTip(f"عادت {jalali.to_persian_digits(idx + 1)}")
            edit.textChanged.connect(lambda text, i=idx: self._on_habit_label_changed(i, text))
            cb = QCheckBox()
            cb.setFixedSize(16, 16)
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            cb.setToolTip(f"انجام عادت {jalali.to_persian_digits(idx + 1)}")
            cb.toggled.connect(lambda checked, i=idx: self._on_habit_done_changed(i, checked))
            # در RTL: متن (ادیت) راست و چک‌باکس سمت چپ آن، مطابق طرح مرجع
            c_lay.addWidget(edit, 1)
            c_lay.addWidget(cb, 0, Qt.AlignmentFlag.AlignVCenter)
            row, col = divmod(idx, 2)
            habit_grid.addWidget(cell, row, col)
            self.habit_checks.append(cb)
            self.habit_edits.append(edit)
        hb_lay.addLayout(habit_grid)
        hb_lay.addStretch(1)
        bottom.addWidget(self.habit_panel)

        self.notes_panel = QFrame()
        self.notes_panel.setObjectName("notesCard")
        self.notes_panel.setFixedHeight(BOTTOM_CARD_H)
        n_lay = QVBoxLayout(self.notes_panel)
        n_lay.setContentsMargins(0, 0, 0, 0)
        n_lay.setSpacing(0)

        notes_header = QFrame()
        notes_header.setObjectName("tealTitleBar")
        notes_header.setFixedHeight(BOTTOM_HEADER_H)
        nh_lay = QHBoxLayout(notes_header)
        nh_lay.setContentsMargins(10, 0, 10, 0)
        nh_lay.setSpacing(0)
        self.notes_title = QLabel("یادداشت‌ها و ایده‌ها")
        self.notes_title.setObjectName("panelTitleLightSmall")
        self.notes_title.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        nh_lay.addWidget(self.notes_title)
        n_lay.addWidget(notes_header)

        notes_body = QFrame()
        notes_body.setObjectName("cardBody")
        n_lay.addWidget(notes_body, 1)
        nb_lay = QVBoxLayout(notes_body)
        nb_lay.setContentsMargins(16, 4, 16, 3)
        nb_lay.setSpacing(0)
        self.note_lines: list[QLineEdit] = []
        for i in range(5):
            line = QLineEdit()
            line.setObjectName("noteLine")
            line.setFixedHeight(15)
            line.setMaxLength(200)
            if i == 0:
                line.setPlaceholderText("یادداشت‌های این ماه…")
            line.textChanged.connect(lambda text, idx=i: self._on_note_changed(idx, text))
            nb_lay.addWidget(line)
            self.note_lines.append(line)

        month_row = QHBoxLayout()
        month_row.setContentsMargins(0, 0, 0, 0)
        month_row.setSpacing(4)
        month_prefix = QLabel("ماه:")
        month_prefix.setObjectName("monthPrefix")
        self.sheet_month_label = QLabel()
        self.sheet_month_label.setObjectName("monthValue")
        month_row.addWidget(month_prefix)
        month_row.addWidget(self.sheet_month_label)
        month_row.addStretch(1)
        nb_lay.addLayout(month_row)

        bottom.addWidget(self.notes_panel, 1)
        sheet_lay.addLayout(bottom)

        outer.addWidget(self.sheet, 1)

    # ------------------------------------------------------------ ناوبری ماه

    def _key(self) -> str:
        return models.MonthlyPlan.key_for(self.view_jy, self.view_jm)

    def change_month(self, delta: int):
        self.flush_pending()
        jm = self.view_jm + delta
        jy = self.view_jy
        if jm > 12:
            jm = 1
            jy += 1
        elif jm < 1:
            jm = 12
            jy -= 1
        self.view_jy, self.view_jm = jy, jm
        self.refresh()

    def go_today(self):
        self.flush_pending()
        self.view_jy, self.view_jm, _ = jalali.date_to_jalali(_dt.date.today())
        self.refresh()

    # ------------------------------------------------------------ رفرش/همگام‌سازی

    def _days_in_view_month(self) -> int:
        return jalali.jalali_month_days(self.view_jy, self.view_jm)

    def _today_day_in_view(self) -> int | None:
        tjy, tjm, tjd = jalali.date_to_jalali(_dt.date.today())
        return tjd if (tjy, tjm) == (self.view_jy, self.view_jm) else None

    def _apply_grid_data(self):
        days = self._days_in_view_month()
        today_day = self._today_day_in_view()
        self.grid.set_month_data(self.plan, days, today_day)
        self.grid_header.set_month_data(days, today_day)

    def _align_board_header(self, *_args):
        """هم‌عرض کردن نوار عنوان ثابت با viewport جدول (با/بدون اسکرول‌بار)."""
        if not hasattr(self, "board_header_wrap"):
            return
        scroll = self.middle_scroll
        vp = scroll.viewport()
        if vp is None:
            return
        geo = vp.geometry()
        left = max(0, int(geo.x()))
        right = max(0, int(scroll.width() - geo.x() - geo.width()))
        lay = self.board_header_wrap.layout()
        if lay is not None:
            margins = lay.contentsMargins()
            if margins.left() != left or margins.right() != right:
                lay.setContentsMargins(left, 0, right, 0)

    def eventFilter(self, obj, event):
        if (hasattr(self, "middle_scroll") and obj is self.middle_scroll.viewport()
                and event.type() == QEvent.Type.Resize):
            self._align_board_header()
        return super().eventFilter(obj, event)

    def refresh(self):
        self._sync_plan_from_store()
        month_text = (f"{jalali.PERSIAN_MONTHS[self.view_jm - 1]} "
                      f"{jalali.to_persian_digits(self.view_jy)}")
        self.month_label.setText(month_text)
        self.sheet_month_label.setText(month_text)
        if self._pending_widget_sync:
            self._load_widgets_from_plan()
            self._pending_widget_sync = False
        self._apply_grid_data()
        QTimer.singleShot(0, self._align_board_header)

    def _sync_plan_from_store(self):
        """انتخاب پلن درست ماه؛ همگام با بازیابی بکاپ/ریست استور."""
        stored = self.store.monthly_plans.get(self._key())
        same_month = (self.plan is not None and self.plan.jy == self.view_jy
                      and self.plan.jm == self.view_jm)
        if not same_month:
            if stored is not None:
                self.plan = stored
                self._persisted = True
            else:
                self.plan = models.MonthlyPlan(jy=self.view_jy, jm=self.view_jm)
                self._persisted = False
            self._pending_widget_sync = True
            return
        if stored is self.plan:
            return
        if stored is not None:
            # استور عوض شده (بازیابی بکاپ/بارگذاری مجدد) → نسخه استور
            self.plan = stored
            self._persisted = True
            self._pending_widget_sync = True
        elif self._persisted:
            # پلن ذخیره‌شده از استور حذف شده (ریست/بکاپ قدیمی)
            self.plan = models.MonthlyPlan(jy=self.view_jy, jm=self.view_jm)
            self._persisted = False
            self._pending_widget_sync = True

    def _build_priority_rows(self, count: int):
        """ساخت/بازسازی ردیف‌های پنل اولویت‌ها (بدون دست‌زدن به داده)."""
        lay = self.priority_rows_layout
        while lay.count():
            item = lay.takeAt(0)
            old = item.widget()
            if old is not None:
                old.hide()
                old.setParent(None)
                old.deleteLater()
        self.priority_rows = []
        self.priority_fields = []
        self.priority_num_labels = []
        self.priority_remove_btns = []
        count = max(1, int(count))
        for i in range(count):
            row_w = QFrame()
            row_w.setObjectName("priorityRow")
            row_w.setMinimumHeight(MIN_ROW_H)
            row_w.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
            row_lay = QHBoxLayout(row_w)
            row_lay.setContentsMargins(0, 0, 0, 0)
            row_lay.setSpacing(5)
            num = QLabel(jalali.to_persian_digits(i + 1))
            num.setObjectName("priorityNum")
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num.setFixedSize(18, 18)
            edit = QLineEdit()
            edit.setFixedHeight(22)
            edit.setMaxLength(70)
            edit.setPlaceholderText("افزودن مورد جدید…")
            edit.setToolTip(f"اولویت {jalali.to_persian_digits(i + 1)}")
            edit.textChanged.connect(lambda text, idx=i: self._on_priority_changed(idx, text))
            row_lay.addWidget(num, 0, Qt.AlignmentFlag.AlignVCenter)
            row_lay.addWidget(edit, 1)
            btn = None
            if i >= models.MONTHLY_ROWS:
                btn = QPushButton("✕")
                btn.setObjectName("removePriorityBtn")
                btn.setFixedSize(18, 18)
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.setToolTip(f"حذف اولویت {jalali.to_persian_digits(i + 1)}")
                btn.setAccessibleName(f"حذف اولویت {jalali.to_persian_digits(i + 1)}")
                btn.clicked.connect(lambda _checked=False, idx=i: self._confirm_remove_priority(idx))
                row_lay.addWidget(btn, 0, Qt.AlignmentFlag.AlignVCenter)
            lay.addWidget(row_w, 1)
            self.priority_rows.append(row_w)
            self.priority_fields.append(edit)
            self.priority_num_labels.append(num)
            self.priority_remove_btns.append(btn)
        self._update_board_height()

    def _update_board_height(self):
        """حداقل ارتفاع ناحیه میانی را با تعداد ردیف‌ها هم‌گام می‌کند؛ مازاد → اسکرول."""
        rows = max(1, len(self.priority_fields))
        self.middle_inner.setMinimumHeight(rows * MIN_ROW_H)
        if hasattr(self, "btn_add_priority"):
            self.btn_add_priority.setEnabled(
                self.plan is not None and len(self.priority_fields) < models.MONTHLY_MAX_ROWS)
        QTimer.singleShot(0, self._align_board_header)

    def _sync_priority_widgets(self):
        """همگام‌سازی ردیف‌های پنل اولویت با self.plan (بعد از افزودن/حذف/بازآوری)."""
        if self.plan is None:
            return
        self._loading = True
        try:
            if len(self.priority_fields) != len(self.plan.priorities):
                self._build_priority_rows(len(self.plan.priorities))
            for i, field in enumerate(self.priority_fields):
                if i < len(self.plan.priorities):
                    field.setText(self.plan.priorities[i])
                field.setCursorPosition(0)
        finally:
            self._loading = False
        self._apply_grid_data()

    def _load_widgets_from_plan(self):
        if self.plan is None:
            return
        self._loading = True
        try:
            if len(self.priority_fields) != len(self.plan.priorities) or not self.priority_fields:
                self._build_priority_rows(len(self.plan.priorities))
            for i, field in enumerate(self.priority_fields):
                field.setText(self.plan.priorities[i])
                field.setCursorPosition(0)
            for i, (cb, edit) in enumerate(zip(self.habit_checks, self.habit_edits)):
                habit = self.plan.habits[i]
                cb.setChecked(habit.done)
                edit.setText(habit.label)
                edit.setCursorPosition(0)
            lines = (self.plan.notes or "").split("\n")
            for i, line_edit in enumerate(self.note_lines):
                line_edit.setText(lines[i] if i < len(lines) else "")
                line_edit.setCursorPosition(0)
            self._update_board_height()
        finally:
            self._loading = False

    def _touch(self):
        if self.plan is None:
            return
        self.store.set_monthly_plan(self.plan)
        self._persisted = True
        self._save_timer.start()

    def flush_pending(self):
        """ذخیره فوری تغییرات معلق روی دیسک (قبل از سوییچ ماه/بستن)."""
        if self._save_timer.isActive():
            self._save_timer.stop()
            self.store.save()

    def hideEvent(self, event):
        self.flush_pending()
        super().hideEvent(event)

    # ------------------------------------------------------------ ورودی‌ها

    def _on_priority_changed(self, idx: int, text: str):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.priorities):
            self.plan.priorities[idx] = text
            self._touch()

    # ------------------------------------------------------------ افزودن/حذف اولویت

    def add_priority(self) -> int | None:
        """افزودن ردیف جدید به «اولویت‌های ماه» و هم‌زمان به جدول روزها."""
        if self.plan is None:
            return None
        row = self.plan.add_priority()
        if row is None:
            self.window.toast.show_message(
                f"حداکثر {jalali.to_persian_digits(models.MONTHLY_MAX_ROWS)} اولویت مجاز است")
            return None
        self._sync_priority_widgets()
        self._touch()
        self._reveal_priority_row(row)
        return row

    def _reveal_priority_row(self, row: int):
        if not (0 <= row < len(self.priority_fields)):
            return
        lay = self.sheet.layout()
        if lay is not None:
            lay.activate()
        QTimer.singleShot(0, lambda: self._finish_reveal_priority_row(row))

    def _finish_reveal_priority_row(self, row: int):
        if not (0 <= row < len(self.priority_fields)):
            return
        self.middle_scroll.ensureWidgetVisible(self.priority_rows[row], 0, 4)
        self.priority_fields[row].setFocus(Qt.FocusReason.OtherFocusReason)

    def _confirm_remove_priority(self, row: int):
        if self.plan is None or not self.plan.can_remove_priority(row):
            return
        label = self.plan.priorities[row].strip()
        has_marks = any(k.startswith(f"{row}:") for k in self.plan.marks)
        if label or has_marks:
            title = f"مورد «{label}»" if label else f"اولویت {jalali.to_persian_digits(row + 1)}"
            answer = QMessageBox.question(
                self, "حذف مورد",
                f"{title} و علامت‌های آن از پلنر حذف شود؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.remove_priority(row)

    def remove_priority(self, row: int) -> bool:
        """حذف ردیف اضافه (بعد از ۱۰ ردیف پایه) همراه با اصلاح علامت‌های جدول."""
        if self.plan is None or not self.plan.remove_priority(row):
            return False
        self._sync_priority_widgets()
        self._touch()
        return True

    def _on_cell_clicked(self, row: int, day: int):
        if self.plan is None:
            return
        if not (0 <= row < len(self.plan.priorities)):
            return
        if day > jalali.jalali_month_days(self.view_jy, self.view_jm):
            return
        self.plan.toggle_mark(row, day)
        self._touch()
        self.grid.update()

    def _on_habit_done_changed(self, idx: int, checked: bool):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.habits):
            self.plan.habits[idx].done = bool(checked)
            self._touch()

    def _on_habit_label_changed(self, idx: int, text: str):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.habits):
            self.plan.habits[idx].label = text
            self._touch()

    def _on_note_changed(self, _idx: int, _text: str):
        if self._loading or self.plan is None:
            return
        self.plan.notes = "\n".join(line.text() for line in self.note_lines).rstrip("\n")
        self._touch()

    # ------------------------------------------------------------ خروجی PDF

    def export_pdf(self, path: str) -> str:
        """ذخیره برگه پلنر ماهانه به‌صورت PDF (A4 افقی) — همه ردیف‌ها حتی وقتی اسکرول دارند."""
        self.flush_pending()
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        writer = QPdfWriter(path)
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        writer.setPageOrientation(QPageLayout.Orientation.Landscape)
        writer.setPageMargins(QMarginsF(8, 8, 8, 8), QPageLayout.Unit.Millimeter)
        writer.setResolution(150)
        writer.setTitle("پلنر ماهانه")
        self._render_full_sheet(writer)
        return path

    def _render_full_sheet(self, writer: QPdfWriter):
        """رندر برگه کامل در PDF؛ اگر ردیف‌ها از دید باز بیشتر باشند برگه موقتاً بلند می‌شود."""
        scroll = self.middle_scroll
        rows = max(1, len(self.priority_fields))
        need_inner = rows * MIN_ROW_H
        saved_min = self.sheet.minimumHeight()
        saved_policy = scroll.verticalScrollBarPolicy()
        page_lay = self.layout()
        sheet_lay = self.sheet.layout()
        expanded = False
        try:
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            deficit = need_inner - scroll.viewport().height()
            if deficit > 0:
                expanded = True
                self.sheet.setMinimumHeight(self.sheet.height() + deficit)
                if page_lay is not None:
                    page_lay.activate()
                if sheet_lay is not None:
                    sheet_lay.activate()
                QApplication.processEvents()
                self._align_board_header()
            if sheet_lay is not None:
                sheet_lay.activate()
            painter = QPainter(writer)
            try:
                page_w, page_h = float(writer.width()), float(writer.height())
                sw, sh = float(max(1, self.sheet.width())), float(max(1, self.sheet.height()))
                scale = min(page_w / sw, page_h / sh)
                tw, th = sw * scale, sh * scale
                painter.translate((page_w - tw) / 2.0, (page_h - th) / 2.0)
                painter.scale(scale, scale)
                self.sheet.render(painter, QPoint(0, 0))
            finally:
                painter.end()
        finally:
            self.sheet.setMinimumHeight(saved_min)
            scroll.setVerticalScrollBarPolicy(saved_policy)
            if expanded:
                if page_lay is not None:
                    page_lay.activate()
                if sheet_lay is not None:
                    sheet_lay.activate()
                QApplication.processEvents()
                self._align_board_header()

    def export_pdf_dialog(self):
        self.flush_pending()
        key = self.plan.key() if self.plan is not None else self._key()
        base_dir = (QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation) or os.path.expanduser("~"))
        default_path = os.path.join(base_dir, f"planer-mahane-{key}.pdf")
        path, _ = QFileDialog.getSaveFileName(
            self, "خروجی PDF پلنر ماهانه", default_path, "PDF (*.pdf)")
        if not path:
            return
        try:
            self.export_pdf(path)
        except Exception as exc:  # خطای دسترسی/دیسک
            QMessageBox.warning(self, "خطا در خروجی PDF", f"ذخیره فایل ناموفق بود:\n{exc}")
            return
        self.window.toast.show_message("PDF پلنر ماهانه ذخیره شد 📄")
