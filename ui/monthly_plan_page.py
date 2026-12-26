"""صفحه پلنر ماهانه — برگه سبز برنامه‌ریزی ماهانه با جدول ۳۱ روزه، اولویت‌ها، عادت‌ها و یادداشت."""
from __future__ import annotations

import datetime as _dt
import os

from PyQt6.QtCore import (
    QEvent, QMarginsF, QPoint, QPointF, QRectF, QStandardPaths, Qt, QTimer, pyqtSignal,
)
from PyQt6.QtGui import (
    QColor, QFont, QPageLayout, QPageSize, QPainter, QPainterPath, QPalette,
    QPdfWriter, QPen,
)
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout,
    QWidget,
)

from ..core import jalali, models
from . import theme
from .widgets import SectionHeader

# هندسه مشترک جدول و پنل اولویت‌ها: هدر جدول = ارتفاع نوار عنوان پنل
GRID_HEADER_H = 26
MIN_ROW_H = 26

# پالت برگه سبز (شبیه نمونه کاغذی/چاپی): کاغذ کرم + مرکب سبز تیره + ردیف‌های سبز روشن
PAPER = "#fbf8ee"
ROW_TINT = "#e8f1e5"
ROW_OFF = "#f4f0e4"
HEADER_TINT = "#eef5eb"
MARK_TINT = "#c7dfcc"
INK = "#2e5e40"
INK_DARK = "#234b33"
INK_SOFT = "#5c8a6b"
LINE = "#6f9d7d"
DOTTED = "#9dbfa6"
LEAF = "#4f8a5b"

# سبک‌دهی برگه و فرزندانش (قواعد خاص‌تر تم تیره سراسری را بازنویسی می‌کنند)
_SHEET_QSS = f"""
QFrame#monthlySheet {{
    background-color: {PAPER};
    border: 2px solid {INK};
    border-radius: 16px;
}}
QFrame#monthlySheet QWidget {{ background-color: transparent; }}
QFrame#monthlySheet QLabel {{ background: transparent; color: {INK}; }}
QFrame#monthlySheet QLabel#sheetTitle {{
    font-size: 18px; font-weight: 900; color: {INK};
}}
QFrame#monthlySheet QLabel#sheetMonth {{
    font-size: 11px; font-weight: 700; color: {INK_SOFT};
}}
QFrame#monthlySheet QLabel#panelTitle {{
    font-size: 13px; font-weight: 800; color: {INK};
}}
QFrame#monthlySheet QFrame#paperPanel {{
    background: transparent;
    border: 1.5px solid {LINE};
    border-radius: 10px;
}}
QFrame#monthlySheet QFrame#priorityHeader {{
    background: transparent;
    border: 1.5px solid {LINE};
    border-bottom: 0px;
    border-top-left-radius: 10px; border-top-right-radius: 10px;
    border-bottom-left-radius: 0px; border-bottom-right-radius: 0px;
}}
QFrame#monthlySheet QFrame#priorityRowsPanel {{
    background: transparent;
    border: 1.5px solid {LINE};
    border-top: 0px;
    border-top-left-radius: 0px; border-top-right-radius: 0px;
    border-bottom-left-radius: 10px; border-bottom-right-radius: 10px;
}}
QFrame#monthlySheet QLabel#priorityNum {{
    color: {INK}; font-size: 9px; font-weight: 800;
    border: 1px solid {INK}; border-radius: 8px;
    padding: 0px;
}}
QFrame#monthlySheet QLineEdit {{
    background: transparent;
    border: none;
    border-bottom: 1px dotted {DOTTED};
    border-radius: 0px;
    padding: 0px 2px;
    color: {INK_DARK};
    font-size: 12px;
    font-weight: 600;
    selection-background-color: {INK};
    selection-color: {PAPER};
}}
QFrame#monthlySheet QLineEdit:focus {{
    border-bottom: 1px solid {INK};
    background-color: rgba(46, 94, 64, 0.07);
}}
QFrame#monthlySheet QCheckBox {{ background: transparent; spacing: 0px; }}
QFrame#monthlySheet QCheckBox::indicator {{
    width: 13px; height: 13px; border-radius: 3px;
    border: 1.5px solid {INK}; background: transparent;
}}
QFrame#monthlySheet QCheckBox::indicator:hover {{
    background-color: rgba(46, 94, 64, 0.10);
}}
QFrame#monthlySheet QCheckBox::indicator:checked {{
    background-color: {INK}; border-color: {INK};
    image: url("{theme.asset_url('check.svg')}");
}}
QFrame#monthlySheet QScrollArea#boardScroll {{
    background: transparent; border: none;
}}
QFrame#monthlySheet QScrollArea#boardScroll > QWidget > QWidget {{
    background: transparent;
}}
QFrame#monthlySheet QScrollBar:vertical {{
    background: transparent; width: 8px; margin: 0px;
}}
QFrame#monthlySheet QScrollBar::handle:vertical {{
    background: {DOTTED}; border-radius: 4px; min-height: 28px;
}}
QFrame#monthlySheet QScrollBar::handle:vertical:hover {{
    background: {INK_SOFT};
}}
QFrame#monthlySheet QScrollBar::add-line:vertical,
QFrame#monthlySheet QScrollBar::sub-line:vertical {{ height: 0px; }}
QFrame#monthlySheet QPushButton#addPriorityBtn {{
    background: transparent; color: {INK}; border: 1.5px solid {INK_SOFT};
    border-radius: 8px; padding: 0px; font-size: 15px; font-weight: 900;
}}
QFrame#monthlySheet QPushButton#addPriorityBtn:hover {{
    background-color: rgba(46, 94, 64, 0.12); border-color: {INK};
}}
QFrame#monthlySheet QPushButton#addPriorityBtn:pressed {{
    background-color: rgba(46, 94, 64, 0.22);
}}
QFrame#monthlySheet QPushButton#addPriorityBtn:disabled {{
    color: {DOTTED}; border-color: {DOTTED};
}}
QFrame#monthlySheet QPushButton#removePriorityBtn {{
    background: transparent; color: {INK_SOFT}; border: none; border-radius: 6px;
    padding: 0px; font-size: 10px; font-weight: 800;
}}
QFrame#monthlySheet QPushButton#removePriorityBtn:hover {{
    background-color: rgba(190, 60, 50, 0.14); color: #a33a2e;
}}
"""


class LeafOrnament(QWidget):
    """برگ تزئینی سبز کنار عنوان برگه پلنر ماهانه."""

    def __init__(self, mirrored: bool = False, parent=None):
        super().__init__(parent)
        self.mirrored = mirrored
        self.setFixedSize(62, 26)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        if self.mirrored:
            painter.translate(w, 0)
            painter.scale(-1, 1)

        stem = QPainterPath(QPointF(5, h - 6))
        stem.cubicTo(20, h - 10, 36, h - 13, 58, 9)
        stem_pen = QPen(QColor(INK), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(stem_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(stem)

        def leaf(base_x: float, base_y: float, angle: float, length: float,
                 width: float, color: str):
            painter.save()
            painter.translate(base_x, base_y)
            painter.rotate(angle)
            path = QPainterPath(QPointF(0, 0))
            path.quadTo(length * 0.5, -width, length, 0)
            path.quadTo(length * 0.5, width, 0, 0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawPath(path)
            painter.setPen(QPen(QColor(PAPER), 0.8))
            painter.drawLine(QPointF(length * 0.15, 0), QPointF(length * 0.85, 0))
            painter.restore()

        leaf(17, h - 10, -56, 15, 4.4, LEAF)
        leaf(32, h - 13, -24, 17, 4.8, INK_SOFT)
        leaf(46, h - 15, -70, 13, 3.8, LEAF)
        painter.end()


class MonthGrid(QWidget):
    """جدول ۳۱ ستونی پلنر ماهانه — روز ۱ در راست‌ترین ستون (RTL).

    هر ردیف به اولویت هم‌شماره‌اش در پنل «کارها و اولویت‌ها» مربوط است؛ کلیک روی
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
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        w, h, header_h, cell_w, cell_h = self._metrics()
        painter.fillRect(QRectF(0, 0, w, h), QColor(PAPER))

        # ستون روزهای خارج از ماه (مثلاً ۳۱ در ماه ۳۰ روزه)
        for day in range(self.days_in_month + 1, self.cols + 1):
            painter.fillRect(self._cell_rect(0, day), QColor(ROW_OFF))

        # نوار هدر روزها
        if self.with_header:
            painter.fillRect(QRectF(0, 0, w, header_h), QColor(HEADER_TINT))

        # سایه یک‌درمیان ردیف‌ها
        for row in range(0, self.rows, 2):
            painter.fillRect(QRectF(0, header_h + row * cell_h, w, cell_h),
                             QColor(ROW_TINT))

        # خانه‌های علامت‌خورده
        if self.plan is not None:
            for row in range(self.rows):
                for day in range(1, self.days_in_month + 1):
                    if self.plan.is_marked(row, day):
                        painter.fillRect(self._cell_rect(row, day).adjusted(1, 1, -1, -1),
                                         QColor(MARK_TINT))

        # هایلایت خانه زیر موس
        if self._hover is not None:
            row, day = self._hover
            painter.fillRect(self._cell_rect(row, day).adjusted(1, 1, -1, -1),
                             QColor(46, 94, 64, 28))

        # خطوط شبکه (از راست به چپ: ستون روز ۱ در راست)
        line_pen = QPen(QColor(LINE))
        line_pen.setWidthF(0.9)
        painter.setPen(line_pen)
        for i in range(self.cols + 1):
            x = w - i * cell_w
            painter.drawLine(QPointF(x, 0), QPointF(x, h))
        if self.with_header:
            painter.drawLine(QPointF(0, header_h), QPointF(w, header_h))
        for row in range(1, self.rows):
            y = header_h + row * cell_h
            painter.drawLine(QPointF(0, y), QPointF(w, y))
        outer_pen = QPen(QColor(INK))
        outer_pen.setWidthF(1.4)
        painter.setPen(outer_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(0.7, 0.7, w - 1.4, h - 1.4))

        if self.with_header:
            # شماره روزها (ارقام فارسی) — امروز با کپسول سبز مشخص می‌شود
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            header_font = QFont(self.font())
            header_font.setBold(True)
            header_font.setPixelSize(max(9, min(12, int(cell_w * 0.45))))
            painter.setFont(header_font)
            for day in range(1, self.cols + 1):
                num_rect = QRectF(w - day * cell_w, 0, cell_w, header_h)
                disabled = day > self.days_in_month
                if self.today_day == day and not disabled:
                    pill = num_rect.adjusted(1.5, 3.0, -1.5, -3.0)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor(INK))
                    painter.drawRoundedRect(pill, 5, 5)
                    painter.setPen(QColor(PAPER))
                else:
                    painter.setPen(QColor("#b3c7b7") if disabled else QColor(INK))
                painter.drawText(num_rect, Qt.AlignmentFlag.AlignCenter,
                                 jalali.to_persian_digits(day))

        # تیک خانه‌های علامت‌خورده
        if self.plan is not None:
            check_pen = QPen(QColor(INK), 1.8, Qt.PenStyle.SolidLine,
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
    """نوار ثابت شماره روزهای جدول — بیرون از ناحیه اسکرول تا همیشه دیده شود."""

    def __init__(self, cols: int = models.MONTHLY_DAYS, parent=None):
        super().__init__(parent)
        self.cols = cols
        self.days_in_month = cols
        self.today_day: int | None = None
        self.setFixedHeight(GRID_HEADER_H)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_month_data(self, days_in_month: int, today_day: int | None = None):
        self.days_in_month = max(0, min(self.cols, int(days_in_month)))
        self.today_day = (today_day if today_day and 1 <= today_day <= self.days_in_month
                          else None)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        w = float(max(1, self.width()))
        h = float(max(1, self.height()))
        cell_w = w / self.cols
        painter.fillRect(QRectF(0, 0, w, h), QColor(PAPER))
        painter.fillRect(QRectF(0, 0, w, h), QColor(HEADER_TINT))

        # خطوط عمودی ستون‌ها + کادر بیرونی بالا و کناره‌ها (ادامه کادر جدول بدنه)
        line_pen = QPen(QColor(LINE))
        line_pen.setWidthF(0.9)
        painter.setPen(line_pen)
        for i in range(self.cols + 1):
            x = w - i * cell_w
            painter.drawLine(QPointF(x, 0), QPointF(x, h))
        outer_pen = QPen(QColor(INK))
        outer_pen.setWidthF(1.4)
        painter.setPen(outer_pen)
        painter.drawLine(QPointF(0.7, 0.7), QPointF(w - 0.7, 0.7))
        painter.drawLine(QPointF(0.7, 0.7), QPointF(0.7, h))
        painter.drawLine(QPointF(w - 0.7, 0.7), QPointF(w - 0.7, h))

        # شماره روزها (ارقام فارسی) — امروز با کپسول سبز مشخص می‌شود
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        header_font = QFont(self.font())
        header_font.setBold(True)
        header_font.setPixelSize(max(9, min(12, int(cell_w * 0.45))))
        painter.setFont(header_font)
        for day in range(1, self.cols + 1):
            num_rect = QRectF(w - day * cell_w, 0, cell_w, h)
            disabled = day > self.days_in_month
            if self.today_day == day and not disabled:
                pill = num_rect.adjusted(1.5, 3.0, -1.5, -3.0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(INK))
                painter.drawRoundedRect(pill, 5, 5)
                painter.setPen(QColor(PAPER))
            else:
                painter.setPen(QColor("#b3c7b7") if disabled else QColor(INK))
            painter.drawText(num_rect, Qt.AlignmentFlag.AlignCenter,
                             jalali.to_persian_digits(day))
        painter.end()


class MonthlyPlanPage(QWidget):
    """پلنر ماهانه با ساختار برگه نمونه: عنوان تزئینی، جدول ۳۱ روزه، اولویت‌ها، عادت‌ها و یادداشت."""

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
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(10)

        self.header = SectionHeader(
            "🗓 پلنر ماهانه",
            "پلنر ماهانه: کارها و اولویت‌ها، جدول روزها، یادداشت‌ها و پیگیری عادت‌ها")
        outer.addWidget(self.header)

        # ---- نوار ابزار: ناوبری ماه + خروجی PDF
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.btn_prev = QPushButton("▶")
        self.btn_prev.setObjectName("iconBtn")
        self.btn_prev.setFixedWidth(40)
        self.btn_prev.setToolTip("ماه قبل")
        self.btn_prev.setAccessibleName("ماه قبل")
        self.btn_prev.clicked.connect(lambda: self.change_month(-1))
        self.btn_next = QPushButton("◀")
        self.btn_next.setObjectName("iconBtn")
        self.btn_next.setFixedWidth(40)
        self.btn_next.setToolTip("ماه بعد")
        self.btn_next.setAccessibleName("ماه بعد")
        self.btn_next.clicked.connect(lambda: self.change_month(1))
        self.btn_today = QPushButton("امروز")
        self.btn_today.clicked.connect(self.go_today)
        self.month_label = QLabel()
        self.month_label.setObjectName("h2")
        self.month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.month_label.setMinimumWidth(108)
        self.hint_label = QLabel(
            "هر ردیف جدول = اولویت هم‌شماره؛ برای علامت‌زدن روز روی خانه‌ها کلیک کن")
        self.hint_label.setObjectName("dim")
        self.hint_label.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 11px;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.btn_pdf = QPushButton("🖨 خروجی PDF")
        self.btn_pdf.setToolTip("ذخیره برگه پلنر ماهانه به‌صورت PDF (A4 افقی)")
        self.btn_pdf.clicked.connect(self.export_pdf_dialog)
        toolbar.addWidget(self.btn_prev)
        toolbar.addWidget(self.month_label)
        toolbar.addWidget(self.btn_next)
        toolbar.addWidget(self.btn_today)
        toolbar.addSpacing(4)
        toolbar.addWidget(self.hint_label, 1)
        toolbar.addWidget(self.btn_pdf)
        outer.addLayout(toolbar)

        # ---- برگه سبز پلنر ماهانه
        self.sheet = QFrame()
        self.sheet.setObjectName("monthlySheet")
        self.sheet.setStyleSheet(_SHEET_QSS)
        self.sheet.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.sheet.setMinimumHeight(470)
        pal = self.sheet.palette()
        placeholder = QColor(INK_SOFT)
        placeholder.setAlpha(150)
        pal.setColor(QPalette.ColorRole.PlaceholderText, placeholder)
        self.sheet.setPalette(pal)
        self.sheet.setAccessibleName("برگه پلنر برنامه‌ریزی ماهانه")
        sheet_lay = QVBoxLayout(self.sheet)
        sheet_lay.setContentsMargins(18, 10, 18, 12)
        sheet_lay.setSpacing(6)

        # عنوان وسط با برگ‌های تزئینی
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        title_row.addStretch()
        title_row.addWidget(LeafOrnament(mirrored=False))
        self.title_label = QLabel("پلنر برنامه‌ریزی ماهانه")
        self.title_label.setObjectName("sheetTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_row.addWidget(self.title_label)
        title_row.addWidget(LeafOrnament(mirrored=True))
        title_row.addStretch()
        sheet_lay.addLayout(title_row)
        self.sheet_month_label = QLabel()
        self.sheet_month_label.setObjectName("sheetMonth")
        self.sheet_month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sheet_lay.addWidget(self.sheet_month_label)

        # ---- ردیف میانی: جدول روزها (چپ) + کارها و اولویت‌ها (راست)
        # نوار عنوان پنل اولویت‌ها و نوار شماره روزهای جدول ثابت می‌مانند و فقط
        # ردیف‌ها داخل یک QScrollArea مشترک اسکرول می‌شوند تا با افزودن ردیف
        # بیشتر از فضای موجود، هر دو هم‌تراز و هم‌زمان حرکت کنند.
        self.middle_board = QWidget()
        board_lay = QVBoxLayout(self.middle_board)
        board_lay.setContentsMargins(0, 0, 0, 0)
        board_lay.setSpacing(0)

        self.board_header_wrap = QWidget()
        self.board_header_wrap.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        board_head_lay = QHBoxLayout(self.board_header_wrap)
        board_head_lay.setContentsMargins(0, 0, 0, 0)
        board_head_lay.setSpacing(12)

        # سربرگ ثابت پنل «کارها و اولویت‌ها» + دکمه افزودن مورد جدید
        self.priority_header = QFrame()
        self.priority_header.setObjectName("priorityHeader")
        self.priority_header.setFixedWidth(236)
        self.priority_header.setFixedHeight(GRID_HEADER_H)
        head_lay = QHBoxLayout(self.priority_header)
        head_lay.setContentsMargins(8, 0, 8, 0)
        head_lay.setSpacing(4)
        self.btn_add_priority = QPushButton("+")
        self.btn_add_priority.setObjectName("addPriorityBtn")
        self.btn_add_priority.setFixedSize(22, 22)
        self.btn_add_priority.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_priority.setToolTip("افزودن مورد جدید به کارها و اولویت‌ها")
        self.btn_add_priority.setAccessibleName("افزودن مورد جدید")
        self.btn_add_priority.clicked.connect(self.add_priority)
        p_title = QLabel("کارها و اولویت‌ها")
        p_title.setObjectName("panelTitle")
        p_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head_lay.addSpacing(22)  # در RTL اول = راست؛ هم‌اندازه دکمه تا عنوان وسط بماند
        head_lay.addWidget(p_title, 1)
        head_lay.addWidget(self.btn_add_priority)
        board_head_lay.addWidget(self.priority_header)

        # سربرگ ثابت شماره روزهای جدول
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
        middle.setSpacing(12)

        self.priority_panel = QFrame()
        self.priority_panel.setObjectName("priorityRowsPanel")
        self.priority_panel.setFixedWidth(236)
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

        # ---- ردیف پایین: عادت و پیگیری (راست) + یادداشت‌ها (چپ)
        bottom = QHBoxLayout()
        bottom.setSpacing(12)

        self.habit_panel = QFrame()
        self.habit_panel.setObjectName("paperPanel")
        self.habit_panel.setFixedWidth(330)
        self.habit_panel.setFixedHeight(150)
        h_lay = QVBoxLayout(self.habit_panel)
        h_lay.setContentsMargins(10, 6, 10, 7)
        h_lay.setSpacing(2)
        h_title = QLabel("عادت و پیگیری")
        h_title.setObjectName("panelTitle")
        h_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h_lay.addWidget(h_title)
        habit_grid = QGridLayout()
        habit_grid.setContentsMargins(0, 2, 0, 0)
        habit_grid.setHorizontalSpacing(12)
        habit_grid.setVerticalSpacing(1)
        habit_grid.setColumnStretch(0, 1)
        habit_grid.setColumnStretch(1, 1)
        self.habit_checks: list[QCheckBox] = []
        self.habit_edits: list[QLineEdit] = []
        for idx in range(models.MONTHLY_HABITS):
            cell = QWidget()
            c_lay = QHBoxLayout(cell)
            c_lay.setContentsMargins(0, 0, 0, 0)
            c_lay.setSpacing(5)
            cb = QCheckBox()
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            cb.setToolTip(f"انجام عادت {jalali.to_persian_digits(idx + 1)}")
            cb.toggled.connect(lambda checked, i=idx: self._on_habit_done_changed(i, checked))
            edit = QLineEdit()
            edit.setFixedHeight(19)
            edit.setMaxLength(40)
            edit.setPlaceholderText("عادت…")
            edit.textChanged.connect(lambda text, i=idx: self._on_habit_label_changed(i, text))
            c_lay.addWidget(cb, 0, Qt.AlignmentFlag.AlignVCenter)
            c_lay.addWidget(edit, 1)
            row, col = divmod(idx, 2)
            habit_grid.addWidget(cell, row, col)
            self.habit_checks.append(cb)
            self.habit_edits.append(edit)
        h_lay.addLayout(habit_grid)
        h_lay.addStretch()
        bottom.addWidget(self.habit_panel)

        self.notes_panel = QFrame()
        self.notes_panel.setObjectName("paperPanel")
        self.notes_panel.setFixedHeight(150)
        n_lay = QVBoxLayout(self.notes_panel)
        n_lay.setContentsMargins(12, 6, 12, 7)
        n_lay.setSpacing(1)
        n_title = QLabel("یادداشت‌ها")
        n_title.setObjectName("panelTitle")
        # در چیدمان RTL فارسی، Qt پرچم AlignRight/AlignLeft را آینه می‌کند؛
        # بنابراین AlignLeft از نظر بصری متن را به لبه راست پنل می‌چسباند.
        n_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        n_lay.addWidget(n_title)
        self.notes_title = n_title
        self.note_lines: list[QLineEdit] = []
        for i in range(5):
            line = QLineEdit()
            line.setFixedHeight(20)
            line.setMaxLength(200)
            if i == 0:
                line.setPlaceholderText("یادداشت‌های این ماه…")
            line.textChanged.connect(lambda text, idx=i: self._on_note_changed(idx, text))
            n_lay.addWidget(line)
            self.note_lines.append(line)
        n_lay.addStretch()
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
            row_w = QWidget()
            row_w.setMinimumHeight(MIN_ROW_H)
            row_w.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
            row_lay = QHBoxLayout(row_w)
            row_lay.setContentsMargins(0, 0, 0, 0)
            row_lay.setSpacing(5)
            num = QLabel(jalali.to_persian_digits(i + 1))
            num.setObjectName("priorityNum")
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num.setFixedSize(17, 17)
            edit = QLineEdit()
            edit.setFixedHeight(19)
            edit.setMaxLength(70)
            edit.setPlaceholderText("مورد جدید…")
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
        """افزودن ردیف جدید به «کارها و اولویت‌ها» و هم‌زمان به جدول روزها."""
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
        writer.setTitle("پلنر برنامه‌ریزی ماهانه")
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
