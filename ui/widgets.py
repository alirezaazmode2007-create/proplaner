"""ویجت‌های سفارشی UI — حلقه پیشرفت، کارت KPI، چیپ وضعیت، Toast، هدر صفحات."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtProperty, QTimer, QSize
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QBrush
from PyQt6.QtWidgets import (
    QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from ..core import jalali
from . import theme


def rtl(layout: QVBoxLayout | QHBoxLayout):
    """چیدمان راست‌به‌چپ."""
    layout.setDirection(QHBoxLayout.Direction.RightToLeft if isinstance(layout, QHBoxLayout)
                        else QVBoxLayout.Direction.RightToLeft)
    return layout


class ProgressRing(QWidget):
    """حلقه پیشرفت انیمیشنی با رنگ‌بندی داینامیک."""

    def __init__(self, size: int = 92, thickness: int = 8, parent=None):
        super().__init__(parent)
        self._progress = 0.0
        self._display = 0.0
        self._thickness = thickness
        self._color = theme.ACCENT_2
        self.setFixedSize(size, size)
        self._anim = QPropertyAnimation(self, b"displayProgress")
        self._anim.setDuration(750)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def get_display(self) -> float:
        return self._display

    def set_display(self, value: float):
        self._display = value
        self.update()

    displayProgress = pyqtProperty(float, get_display, set_display)

    def set_progress(self, value: float, color: str | None = None):
        self._progress = max(0.0, min(100.0, value))
        if color:
            self._color = color
        self._anim.stop()
        self._anim.setStartValue(self._display)
        self._anim.setEndValue(self._progress)
        self._anim.start()

    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        margin = self._thickness / 2 + 2
        rect = self.rect().adjusted(int(margin), int(margin), -int(margin), -int(margin))

        pen = QPen(QColor(theme.BG_ELEV), self._thickness, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(rect, 0, 360 * 16)

        if self._display > 0:
            pen.setColor(QColor(self._color))
            painter.setPen(pen)
            painter.drawArc(rect, 90 * 16, -int(360 * 16 * self._display / 100))

        painter.setPen(QColor(theme.TEXT))
        font = QFont(self.font())
        font.setPointSize(13)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                         jalali.to_persian_digits(f"{int(round(self._display))}٪"))


class KpiCard(QFrame):
    """کارت شاخص داشبورد با آیکون و مقدار بزرگ."""

    def __init__(self, title: str, icon: str = "", color: str | None = None, parent=None):
        super().__init__(parent)
        color = color or theme.ACCENT_2
        self.setObjectName("card")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(2)

        top = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"font-size: 20px; color: {color}; background: transparent;")
        title_label = QLabel(title)
        title_label.setObjectName("kpiTitle")
        top.addWidget(icon_label)
        top.addWidget(title_label)
        top.addStretch()
        lay.addLayout(top)

        self.value_label = QLabel("—")
        self.value_label.setObjectName("kpiValue")
        self.value_label.setStyleSheet(f"color: {color};")
        lay.addWidget(self.value_label)

    def set_value(self, text: str):
        self.value_label.setText(text)


class StatusChip(QLabel):
    """چیپ رنگی وضعیت تسک."""

    @staticmethod
    def _palette(status: str) -> tuple[str, str]:
        return {
            "Done": (theme.GREEN, theme.rgba(theme.GREEN, 0.14)),
            "In Progress": (theme.ORANGE, theme.rgba(theme.ORANGE, 0.14)),
            "Not Done": (theme.TEXT_DIM, theme.rgba(theme.TEXT_DIM, 0.12)),
        }.get(status, (theme.TEXT_DIM, theme.rgba(theme.TEXT_DIM, 0.12)))

    def __init__(self, status: str = "Not Done", parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_status(status)

    def set_status(self, status: str):
        fg, bg = self._palette(status)
        self.setText(status)
        self.setStyleSheet(
            f"color: {fg}; background: {bg}; border-radius: 9px; padding: 3px 12px;"
            "font-size: 11px; font-weight: 700;")


class SectionHeader(QWidget):
    """هدر صفحه: عنوان بزرگ + زیرعنوان + دکمه‌های اکشن."""

    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        # ارتفاع ثابت؛ وگرنه در صفحات کم‌محتوا (مثل دانشگاه) لِی‌اوت فضای اضافه را
        # بین عنوان و زیرعنوان پخش می‌کند و هدر کشیده می‌شود
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 4)
        text_col = QVBoxLayout()
        text_col.setSpacing(0)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("h1")
        self.sub_label = QLabel(subtitle)
        self.sub_label.setObjectName("dim")
        text_col.addWidget(self.title_label)
        text_col.addWidget(self.sub_label)
        lay.addLayout(text_col)
        lay.addStretch()
        self.buttons: list[QPushButton] = []

    def add_button(self, text: str, object_name: str = "primary") -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName(object_name)
        self.layout().addWidget(btn)
        self.buttons.append(btn)
        return btn


class Toast(QLabel):
    """نوتیفیکیشن شیشه‌ای موقت در والد."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setStyleSheet(
            f"background: {theme.BG_ELEV}; color: {theme.TEXT}; border: 1px solid {theme.ACCENT};"
            "border-radius: 12px; padding: 12px 22px; font-size: 14px; font-weight: 700;")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text: str, ms: int = 2400, success: bool = True):
        border = theme.GREEN if success else theme.RED
        self.setStyleSheet(
            f"background: {theme.BG_ELEV}; color: {theme.TEXT}; border: 1px solid {border};"
            "border-radius: 12px; padding: 12px 22px; font-size: 14px; font-weight: 700;")
        self.setText(text)
        self.adjustSize()
        self.move((self.parent().width() - self.width()) // 2, 24)
        self.show()
        self.raise_()
        self._timer.start(ms)


class DeadlineBadge(QLabel):
    """برچسب ددلاین با رنگ وضعیت."""

    @staticmethod
    def _colors(kind: str) -> tuple[str, str]:
        color = {
            "overdue": theme.RED,
            "today": theme.ORANGE,
            "soon": theme.YELLOW,
            "normal": theme.TEXT_DIM,
        }.get(kind, theme.TEXT_DIM)
        bg = {
            "overdue": theme.rgba(theme.RED, 0.14),
            "today": theme.rgba(theme.ORANGE, 0.14),
            "soon": theme.rgba(theme.YELLOW, 0.12),
            "normal": "transparent",
        }.get(kind, "transparent")
        return color, bg

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        # QLabel با wordWrap در sizeHint عرض را نصفه/باریک اعلام می‌کند و حتی با
        # فضای کافی متن را دوخطی می‌کند؛ عرض تک‌خطی را اعلام می‌کنیم و در فضای کم
        # خود QLabel با wordWrap/minimumSizeHint می‌شکند.
        if self.wordWrap() and self.text():
            fm = self.fontMetrics()
            return QSize(fm.horizontalAdvance(self.text()) + 18,
                         max(fm.height() + 8, 20))
        return super().sizeHint()

    def set_deadline(self, label: str, kind: str):
        color, bg = self._colors(kind)
        self.setText(label)
        self.setStyleSheet(
            f"color: {color}; background: {bg}; border-radius: 8px; padding: 3px 8px;"
            "font-size: 10px; font-weight: 700;")
        self.ensurePolished()
        self.updateGeometry()


def dialog_buttons(dialog, ok_text: str = "ذخیره", cancel_text: str = "انصراف") -> QDialogButtonBox:
    """نوار دکمه‌های استاندارد دیالوگ با متن فارسی."""
    box = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    ok_btn = box.button(QDialogButtonBox.StandardButton.Ok)
    cancel_btn = box.button(QDialogButtonBox.StandardButton.Cancel)
    if ok_btn is not None:
        ok_btn.setText(ok_text)
    if cancel_btn is not None:
        cancel_btn.setText(cancel_text)
    box.accepted.connect(dialog.accept)
    box.rejected.connect(dialog.reject)
    return box


class AutoHeightList(QListWidget):
    """لیست با آیتم‌های ویجت‌دار که ارتفاع هر ردیف با عرض واقعی لیست تنظیم می‌شود.

    QListWidget برای آیتم‌هایی که ویجت سفارشی دارند از sizeHint همان لحظه
    استفاده می‌کند و برای QLabelهای چندخطی (wordWrap) پیش از چیدمان، ارتفاع
    اشتباه/کوچک می‌دهد؛ این کلاس هنگام تغییر عرض، ارتفاع ردیف‌ها را بازمحاسبه می‌کند.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._auto_rows: list[tuple[QListWidgetItem, QWidget, int]] = []
        self._last_fit_width = -1
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setUniformItemSizes(False)

    def clear(self):
        self._auto_rows = []
        self._last_fit_width = -1
        super().clear()

    def _fit_row(self, item: QListWidgetItem, widget: QWidget, min_height: int):
        width = self.viewport().width()
        if width < 120:  # هنوز چیدمان/نمایش اولیه انجام نشده
            width = 360
        inner = max(80, width - 12)
        height = 0
        lay = widget.layout()
        if lay is not None and lay.hasHeightForWidth():
            height = lay.heightForWidth(inner)
        elif widget.hasHeightForWidth():
            height = widget.heightForWidth(inner)
        if height <= 0:
            height = widget.sizeHint().height()
        height = max(height, widget.minimumSizeHint().height(), min_height, 20)
        item.setSizeHint(QSize(0, height))
        widget.setMinimumHeight(height)

    def add_widget_row(self, item: QListWidgetItem, widget: QWidget, min_height: int = 0):
        """افزودن ردیف با ویجت سفارشی و محاسبه ارتفاع درست."""
        self.addItem(item)
        self.setItemWidget(item, widget)
        self._auto_rows.append((item, widget, min_height))
        self._fit_row(item, widget, min_height)

    def refit_rows(self):
        self._last_fit_width = -1
        self._refit_if_needed()

    def _refit_if_needed(self):
        if not self._auto_rows:
            return
        width = self.viewport().width()
        if width == self._last_fit_width:
            return
        self._last_fit_width = width
        alive = []
        for item, widget, min_height in self._auto_rows:
            try:
                self._fit_row(item, widget, min_height)
                alive.append((item, widget, min_height))
            except RuntimeError:  # ویجت حذف شده
                continue
        self._auto_rows = alive

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refit_if_needed()


def fit_list_item(list_widget: QListWidget, item: QListWidgetItem, widget: QWidget,
                  min_height: int = 0):
    """تنظیم ارتفاع آیتم لیست با ویجت سفارشی با احتساب شکسته‌شدن متن‌ها."""
    if isinstance(list_widget, AutoHeightList):
        list_widget._fit_row(item, widget, min_height)
        return
    width = list_widget.viewport().width()
    if width < 120:
        width = 360
    inner = max(80, width - 12)
    height = 0
    lay = widget.layout()
    if lay is not None and lay.hasHeightForWidth():
        height = lay.heightForWidth(inner)
    elif widget.hasHeightForWidth():
        height = widget.heightForWidth(inner)
    if height <= 0:
        height = widget.sizeHint().height()
    height = max(height, widget.minimumSizeHint().height(), min_height, 20)
    item.setSizeHint(QSize(0, height))
    widget.setMinimumHeight(height)


def add_widget_item(list_widget: QListWidget, item: QListWidgetItem, widget: QWidget,
                    min_height: int = 0):
    """افزودن آیتم به لیست به‌همراه ویجت سفارشی و ارتفاع درست."""
    list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    if isinstance(list_widget, AutoHeightList):
        list_widget.add_widget_row(item, widget, min_height)
        return
    list_widget.addItem(item)
    list_widget.setItemWidget(item, widget)
    fit_list_item(list_widget, item, widget, min_height)


def hline() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(f"color: {theme.BORDER}; background: {theme.BORDER}; max-height: 1px;")
    return line


def make_card() -> tuple[QFrame, QVBoxLayout]:
    """ساخت کارت آماده و برگرداندن (کارت، چیدمان)."""
    card = QFrame()
    card.setObjectName("card")
    lay = QVBoxLayout(card)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(10)
    return card, lay
