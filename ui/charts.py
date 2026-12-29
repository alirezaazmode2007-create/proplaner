"""نمودارهای سبک تیره با QPainter — فارسی/RTL بومی بدون وابستگی به matplotlib.

همه نمودارها با QPainter و شکل‌دهی متن Qt رسم می‌شوند تا حروف فارسی
به‌درستی متصل و راست‌به‌چپ نمایش داده شوند و ارقام فارسی یکدست باشند.
"""
from __future__ import annotations

import datetime as _dt

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QSizePolicy, QWidget

from ..core import jalali
from . import theme

_ALIGN_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
_ALIGN_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
_ALIGN_CENTER = Qt.AlignmentFlag.AlignCenter
_ALIGN_TOP_CENTER = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop


def _fa_num(text: str) -> str:
    """ارقام فارسی + ممیز فارسی."""
    return jalali.to_persian_digits(str(text)).replace(".", "٫")


def _font(canvas: QWidget, px: int, bold: bool = False) -> QFont:
    font = QFont(canvas.font())
    font.setPixelSize(px)
    font.setBold(bold)
    return font


class ChartCanvas(QWidget):
    """بوم سبک نمودار؛ تابع رسم را در paintEvent اجرا می‌کند."""

    def __init__(self, width: float = 5.0, height: float = 3.0, parent=None):
        super().__init__(parent)
        self._draw_fn = None
        self._empty_text = "داده‌ای نیست"
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(150)

    def set_draw(self, fn):
        self._draw_fn = fn
        self.update()

    def set_empty(self, text: str = "داده‌ای نیست"):
        self._draw_fn = None
        self._empty_text = text
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(420, 190)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        # در ویجت RTL، QPainter پرچم‌های AlignLeft/AlignRight را آینه می‌کند؛ با
        # LTR کردن جهت چیدمانِ painter، پرچم‌ها دقیقاً فیزیکی می‌مانند (راست=راست).
        # شکل‌دهی و ترتیب متن فارسی همچنان توسط موتور متن و بر اساس محتوا RTL است.
        painter.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        if self._draw_fn is None:
            painter.setFont(_font(self, 13))
            painter.setPen(QColor(theme.TEXT_DIM))
            painter.drawText(QRectF(self.rect()), _ALIGN_CENTER, self._empty_text)
        else:
            self._draw_fn(painter, QRectF(self.rect()))
        painter.end()


def make_canvas(width=5, height=3, dpi=100) -> ChartCanvas:
    return ChartCanvas(width, height)


def style_axes(ax):  # سازگاری با کد قدیمی (در رسم QPainter کاربردی ندارد)
    return ax


# ---------------------------------------------------------------- نوار افقی فازها

def barh_phases(canvas: ChartCanvas, labels: list[str], values: list[float],
                colors: list[str] | None = None):
    """نمودار میله‌ای افقی پیشرفت فازها (برچسب راست، میله از راست به چپ)."""
    labels = [str(x) for x in (labels or [])]
    values = [max(0.0, min(100.0, float(v))) for v in (values or [])]
    n = min(len(labels), len(values))
    labels, values = labels[:n], values[:n]
    colors = list(colors or [theme.ACCENT] * n)
    if n == 0:
        canvas.setMinimumHeight(170)
        canvas.set_empty("داده‌ای نیست")
        return
    canvas.setMinimumHeight(min(700, max(172, 50 + n * 22)))

    def draw(p: QPainter, rect: QRectF):
        w, h = rect.width(), rect.height()
        p.setFont(_font(canvas, 13, True))
        p.setPen(QColor(theme.TEXT))
        p.drawText(QRectF(0, 2, w, 22), _ALIGN_RIGHT, "پیشرفت فازها")

        top = 30.0
        bottom = h - 8.0
        row_h = max(6.0, (bottom - top) / n)
        label_w = min(220.0, max(84.0, w * 0.34))
        pct_w = 44.0
        gap = 8.0
        bar_x0 = pct_w + gap
        bar_x1 = w - label_w - gap
        bar_w = max(20.0, bar_x1 - bar_x0)

        p.setFont(_font(canvas, 11))
        fm = p.fontMetrics()
        for i, (label, val) in enumerate(zip(labels, values)):
            row_top = top + row_h * i
            cy = row_top + row_h / 2
            bar_h = min(14.0, max(5.0, row_h * 0.56))
            by = cy - bar_h / 2

            # برچسب فاز (راست)
            p.setPen(QColor(theme.TEXT))
            text = fm.elidedText(label, Qt.TextElideMode.ElideRight, int(label_w))
            p.drawText(QRectF(w - label_w, row_top, label_w, row_h), _ALIGN_RIGHT, text)

            # مسیر میله
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.BG_ELEV))
            p.drawRoundedRect(QRectF(bar_x0, by, bar_w, bar_h), bar_h / 2, bar_h / 2)

            # میله پر (از راست به چپ)
            fill_w = bar_w * val / 100.0
            if fill_w > 0.4:
                color = colors[i] if i < len(colors) else theme.ACCENT
                p.setBrush(QColor(color))
                radius = min(bar_h / 2, fill_w / 2)
                p.drawRoundedRect(QRectF(bar_x1 - fill_w, by, fill_w, bar_h), radius, radius)

            # درصد (چپ)
            p.setPen(QColor(theme.TEXT))
            p.drawText(QRectF(0, row_top, pct_w, row_h), _ALIGN_LEFT,
                       jalali.to_persian_digits(f"{val:.0f}٪"))

    canvas.set_draw(draw)


# ---------------------------------------------------------------- دونات وضعیت

def donut_status(canvas: ChartCanvas, done: int, in_progress: int, not_done: int):
    """دونات وضعیت تسک‌ها همراه افسانه."""
    done, in_progress, not_done = max(0, int(done)), max(0, int(in_progress)), max(0, int(not_done))
    canvas.setMinimumHeight(156)

    def draw(p: QPainter, rect: QRectF):
        w, h = rect.width(), rect.height()
        cy = h / 2.0
        d = min(h - 14.0, 136.0, max(90.0, w * 0.42))
        cx = 12.0 + d / 2.0
        ring_w = max(9.0, d * 0.125)
        box = QRectF(cx - d / 2 + ring_w / 2 + 2, cy - d / 2 + ring_w / 2 + 2,
                     d - ring_w - 4, d - ring_w - 4)
        total = done + in_progress + not_done

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(theme.BORDER), ring_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        p.drawEllipse(box)
        segments = [(done, theme.GREEN), (in_progress, theme.ORANGE), (not_done, theme.CHART_NOT_DONE)]
        if total > 0:
            start = 90 * 16
            for val, col in segments:
                if val <= 0:
                    continue
                span = -int(round(360 * 16 * val / total))
                p.setPen(QPen(QColor(col), ring_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                p.drawArc(box, start, span)
                start += span

        pct = (done / total * 100.0) if total else 0.0
        p.setPen(QColor(theme.TEXT))
        p.setFont(_font(canvas, 20, True))
        p.drawText(QRectF(cx - d / 2, cy - 25, d, 28), _ALIGN_CENTER,
                   jalali.to_persian_digits(f"{pct:.0f}٪"))
        p.setPen(QColor(theme.TEXT_DIM))
        p.setFont(_font(canvas, 10))
        p.drawText(QRectF(cx - d / 2, cy + 3, d, 18), _ALIGN_CENTER, "انجام شده")

        # افسانه در سمت راست
        lx = cx + d / 2 + 14.0
        dot_x = w - 14.0
        text_right = dot_x - 12.0
        text_w = max(10.0, text_right - lx)
        rows = [("انجام شد", done, theme.GREEN),
                ("در حال انجام", in_progress, theme.ORANGE),
                ("شروع نشده", not_done, theme.CHART_NOT_DONE)]
        row_h = 24.0
        top = cy - row_h * 1.5
        p.setFont(_font(canvas, 11))
        fm = p.fontMetrics()
        for i, (label, val, col) in enumerate(rows):
            ry = top + i * row_h + row_h / 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(col))
            p.drawEllipse(QPointF(dot_x, ry), 4.5, 4.5)
            p.setPen(QColor(theme.TEXT))
            text = fm.elidedText(f"{label}: {jalali.to_persian_digits(val)}",
                                 Qt.TextElideMode.ElideRight, int(text_w))
            p.drawText(QRectF(lx, ry - row_h / 2, text_w, row_h), _ALIGN_RIGHT, text)

    canvas.set_draw(draw)


# ---------------------------------------------------------------- روند معدل

def gpa_trend(canvas: ChartCanvas, labels: list[str], gpas: list[float]):
    """نمودار خطی روند معدل ترم‌ها (بازه ۰ تا ۲۰)."""
    labels = [str(x) for x in (labels or [])]
    gpas = [float(x) for x in (gpas or [])]
    n = min(len(labels), len(gpas))
    labels, gpas = labels[:n], gpas[:n]
    if n == 0:
        canvas.setMinimumHeight(180)
        canvas.set_empty("داده‌ای نیست")
        return
    canvas.setMinimumHeight(190)

    def draw(p: QPainter, rect: QRectF):
        w, h = rect.width(), rect.height()
        p.setFont(_font(canvas, 13, True))
        p.setPen(QColor(theme.TEXT))
        p.drawText(QRectF(0, 2, w, 22), _ALIGN_RIGHT, "روند معدل ترم‌ها")

        left, right, top, bottom = 36.0, 16.0, 36.0, 34.0
        plot = QRectF(left, top, max(20.0, w - left - right), max(20.0, h - top - bottom))

        # خطوط افقی و برچسب محور عمودی
        p.setFont(_font(canvas, 10))
        fm = p.fontMetrics()
        for val in (0, 5, 10, 15, 20):
            y = plot.bottom() - plot.height() * val / 20.0
            p.setPen(QPen(QColor(theme.BORDER), 1))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(0, y - 8, left - 6, 16), _ALIGN_RIGHT,
                       jalali.to_persian_digits(val))

        # مکان افقی نقاط
        if n == 1:
            xs = [plot.center().x()]
        else:
            xs = [plot.left() + plot.width() * i / (n - 1) for i in range(n)]
        pts = [QPointF(x, plot.bottom() - plot.height() * max(0.0, min(20.0, g)) / 20.0)
               for x, g in zip(xs, gpas)]

        # برچسب محور افقی
        slot = plot.width() / max(1, n)
        for x, lab in zip(xs, labels):
            text = fm.elidedText(lab, Qt.TextElideMode.ElideRight, max(24, int(slot - 4)))
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(x - slot / 2, plot.bottom() + 6, slot, 18), _ALIGN_TOP_CENTER, text)

        # سایه زیر خط
        if len(pts) >= 2:
            poly = QPolygonF(pts + [QPointF(pts[-1].x(), plot.bottom()),
                                    QPointF(pts[0].x(), plot.bottom())])
            fill = QColor(theme.ACCENT_2)
            fill.setAlpha(34)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(fill)
            p.drawPolygon(poly)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(theme.ACCENT_2), 2.2))
            p.drawPolyline(QPolygonF(pts))

        # نقاط و مقدار
        p.setFont(_font(canvas, 10, True))
        for pt, g in zip(pts, gpas):
            p.setPen(QPen(QColor(theme.ACCENT_2), 2.2))
            p.setBrush(QColor(theme.BG_CARD))
            p.drawEllipse(pt, 4.5, 4.5)
            label_y = pt.y() - 24 if pt.y() - 24 > 24 else pt.y() + 8
            p.setPen(QColor(theme.TEXT))
            p.drawText(QRectF(pt.x() - 30, label_y, 60, 16), _ALIGN_CENTER, _fa_num(f"{g:.2f}"))

    canvas.set_draw(draw)


# ---------------------------------------------------------------- هیت‌مپ فعالیت

def heatmap_activity(canvas: ChartCanvas, minutes_by_day: dict[_dt.date, int], days: int = 30):
    """هیت‌مپ مطالعه روزهای اخیر (دقیقه مطالعه در هر روز)."""
    canvas.setMinimumHeight(170)
    today = _dt.date.today()
    start = today - _dt.timedelta(days=days - 1)
    grid_start = start - _dt.timedelta(days=(start.weekday() + 2) % 7)
    cols = ((today - grid_start).days // 7) + 1
    max_min = max(minutes_by_day.values()) if minutes_by_day else 0

    def draw(p: QPainter, rect: QRectF):
        w, h = rect.width(), rect.height()
        title = f"فعالیت مطالعه — {jalali.to_persian_digits(days)} روز اخیر (دقیقه)"
        p.setFont(_font(canvas, 13, True))
        if p.fontMetrics().horizontalAdvance(title) > w:
            p.setFont(_font(canvas, 12, True))  # کارت‌های باریک‌تر (۱۱۲۰)
        p.setPen(QColor(theme.TEXT))
        p.drawText(QRectF(0, 2, w, 22), _ALIGN_RIGHT, title)

        area = QRectF(8.0, 32.0, max(20.0, w - 16.0), max(20.0, h - 32.0 - 26.0))
        cell_w = area.width() / max(1, cols)
        cell_h = area.height() / 7.0
        gap = 3.0
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(days):
            day = start + _dt.timedelta(days=i)
            offset = (day - grid_start).days
            col, row = offset // 7, offset % 7
            cell = QRectF(area.left() + col * cell_w + gap / 2,
                          area.top() + row * cell_h + gap / 2,
                          max(2.0, cell_w - gap), max(2.0, cell_h - gap))
            mins = int(minutes_by_day.get(day, 0) or 0)
            if mins > 0 and max_min > 0:
                ratio = 0.30 + 0.70 * (mins / max_min) ** 0.65
                color = QColor(theme.GREEN)
                color.setAlphaF(max(0.0, min(1.0, ratio)))
            else:
                color = QColor(theme.BG_ELEV)
            p.setBrush(color)
            p.drawRoundedRect(cell, 3.0, 3.0)

        # افسانه پایین — با عرض واقعی متن‌ها تا چیزی از کادر بیرون نزند/هم‌پوشانی نکند
        p.setFont(_font(canvas, 10))
        fm = p.fontMetrics()
        legend_mid = h - 13.0
        text_h = float(fm.height())
        text_top = legend_mid - text_h / 2.0
        if max_min > 0:
            # مقیاس رنگ در راست (RTL): «کم» راست‌ترین، مربع‌ها روشن→تیره به سمت چپ، «زیاد» چپ‌تر
            sq = 9.0
            sq_gap = 3.0
            label_gap = 4.0
            w_kam = float(fm.horizontalAdvance("کم"))
            w_ziad = float(fm.horizontalAdvance("زیاد"))
            squares_w = 4 * sq + 3 * sq_gap
            cluster_w = w_kam + label_gap + squares_w + label_gap + w_ziad
            cluster_left = w - cluster_w
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(w - w_kam, text_top, w_kam, text_h), _ALIGN_RIGHT, "کم")
            squares_right = w - w_kam - label_gap
            p.setPen(Qt.PenStyle.NoPen)
            for j in range(4):  # j=0 روشن‌ترین (نزدیک «کم») در راست
                color = QColor(theme.GREEN)
                color.setAlphaF(0.25 + 0.25 * j)
                p.setBrush(color)
                sx = squares_right - j * (sq + sq_gap) - sq
                p.drawRoundedRect(QRectF(sx, legend_mid - sq / 2.0, sq, sq), 2.0, 2.0)
            ziad_right = squares_right - squares_w - label_gap
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(ziad_right - w_ziad, text_top, w_ziad, text_h), _ALIGN_RIGHT, "زیاد")
            # «بیشترین» در سمت چپ؛ اگر جا نبود نسخه کوتاه و در نهایت حذف می‌شود
            text_left = 8.0
            avail = cluster_left - text_left - 12.0
            full = jalali.to_persian_digits(f"بیشترین: {max_min} دقیقه")
            short = jalali.to_persian_digits(f"بیشترین: {max_min}")
            if avail >= fm.horizontalAdvance(full):
                p.drawText(QRectF(text_left, text_top, avail, text_h), _ALIGN_LEFT, full)
            elif avail >= fm.horizontalAdvance(short):
                p.drawText(QRectF(text_left, text_top, avail, text_h), _ALIGN_LEFT, short)
        else:
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(8.0, text_top, max(20.0, w - 16.0), text_h), _ALIGN_LEFT,
                       "این روزها مطالعه‌ای ثبت نشده")

    canvas.set_draw(draw)
