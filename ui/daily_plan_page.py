"""صفحه پلنر روزانه — طرح Daily Planner (۳ هدف برتر، اولویت، حال‌وهوا، آب،
کارهای امروز، زمان‌بندی ساعتی، یادداشت و مرور پایان روز) + تقویم شمسی هم‌تم."""
from __future__ import annotations

import datetime as _dt
import html

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPalette, QPen
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidgetItem, QMessageBox, QPushButton,
    QSizePolicy, QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)

from ..core import jalali, models
from . import theme
from .widgets import AutoHeightList, dialog_buttons

CATS = [
    ("📚 درس", "#4f8cff"),
    ("💻 پروژه", "#7c5cff"),
    ("🗣 زبان", "#00d4aa"),
    ("🏋️ ورزش", "#2ecc71"),
    ("💼 کار", "#f59e0b"),
    ("📌 دیگر", "#8b91a8"),
]
CAT_COLORS = dict(CATS)

MOOD_LABELS = ["خیلی بد", "بد", "معمولی", "خوب", "عالی"]
PRIORITY_LABELS = ["زیاد", "متوسط", "کم"]
REVIEW_QUESTIONS = [
    "آیا به اهدافم رسیدم؟",
    "چه چیز خوبی پیش رفت؟",
    "چه چیزی را بهتر کنم؟",
]


def _with_alpha(color: str, alpha: float) -> QColor:
    """رنگ QColor با شفافیت مشخص (برای QPainter؛ برخلاف QSS، rgba متنی را نمی‌پذیرد)."""
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, float(alpha))))
    return c


def _daily_qss() -> str:
    """سبک‌دهی برگه پلنر روزانه و تقویم آن بر اساس پالت تم فعال."""
    p = theme.daily_palette()
    accent = p["ACCENT"]
    accent2 = p["ACCENT_2"]
    text = p["TEXT"]
    dim = p["TEXT_DIM"]
    card = theme.rgba(p["BG_CARD"], 0.86)
    line = p["LINE"]
    soft = p["ACCENT_SOFT"]
    faint = p["ACCENT_FAINT"]
    border_accent = p["BORDER_ACCENT"]
    red = p["RED"]
    check_url = theme.asset_url("check.svg")
    return f"""
QFrame#dailySheet {{
    background-color: {p['BG']};
    border: 1px solid {theme.rgba(p['BORDER'], 0.85)};
    border-radius: 16px;
}}
QFrame#dailySheet QWidget {{ background-color: transparent; color: {text}; }}
QFrame#dailySheet QLabel {{ background: transparent; color: {text}; }}
QFrame#dailySheet QLabel#dailyTitle {{ font-size: 22px; font-weight: 900; }}
QFrame#dailySheet QLabel#dailySubtitle {{ color: {dim}; font-size: 11px; font-weight: 600; }}
QFrame#dailySheet QFrame#dateCapsule {{
    background-color: {faint};
    border: 1px solid {border_accent};
    border-radius: 11px;
}}
QFrame#dailySheet QLabel#dateLabel {{ color: {dim}; font-size: 10px; }}
QFrame#dailySheet QLabel#dateValue {{
    color: {accent}; font-size: 12px; font-weight: 800;
}}

/* ---------- کارت‌ها ---------- */
QFrame#dailySheet QFrame#dailyCard,
QFrame#dailySheet QFrame#calendarCard,
QFrame#dailySheet QFrame#dayCard {{
    background-color: {card};
    border: 2px solid {border_accent};
    border-radius: 12px;
}}
QFrame#dailySheet QLabel#cardTitle {{ font-size: 12px; font-weight: 800; color: {text}; }}
QFrame#dailySheet QLabel#cardIcon {{
    background-color: {soft};
    color: {accent};
    border: 1px solid {border_accent};
    border-radius: 7px;
    font-size: 12px;
    min-width: 22px; max-width: 22px;
    min-height: 22px; max-height: 22px;
}}
QFrame#dailySheet QLabel#goalNum {{
    background-color: {accent};
    color: #ffffff;
    border-radius: 10px;
    font-size: 10px;
    font-weight: 800;
    min-width: 20px; max-width: 20px;
    min-height: 20px; max-height: 20px;
}}
QFrame#dailySheet QLabel#dim {{ color: {dim}; }}

/* ---------- ورودی‌ها ---------- */
QFrame#dailySheet QLineEdit {{
    background-color: {faint};
    border: 1px solid {line};
    border-radius: 9px;
    padding: 3px 8px;
    color: {text};
    font-size: 11px;
    selection-background-color: {accent};
    selection-color: #ffffff;
}}
QFrame#dailySheet QLineEdit:focus {{ border: 1px solid {accent}; background-color: {soft}; }}
QFrame#dailySheet QLineEdit#goalEdit {{
    border-radius: 12px;
    border: 1px solid {theme.rgba(accent, 0.45)};
    background-color: {faint};
    padding: 3px 10px;
}}
QFrame#dailySheet QLineEdit#goalEdit:focus {{ border: 1px solid {accent}; }}
QFrame#dailySheet QLineEdit#lineEdit {{
    background: transparent;
    border: none;
    border-bottom: 1px solid {line};
    border-radius: 0px;
    padding: 1px 3px;
    font-size: 10px;
}}
QFrame#dailySheet QLineEdit#lineEdit:focus {{
    border-bottom: 1px solid {accent};
    background-color: {theme.rgba(accent, 0.06)};
}}
QFrame#dailySheet QTextEdit#notesEdit {{
    background-color: {faint};
    border: 1px solid {line};
    border-radius: 9px;
    color: {text};
    padding: 3px 7px;
    font-size: 11px;
    selection-background-color: {accent};
    selection-color: #ffffff;
}}
QFrame#dailySheet QTextEdit#notesEdit:focus {{ border: 1px solid {accent}; }}

/* ---------- چک‌باکس‌ها ---------- */
QFrame#dailySheet QCheckBox {{
    spacing: 7px;
    color: {text};
    font-size: 11px;
    font-weight: 600;
    background: transparent;
}}
QFrame#dailySheet QCheckBox#checkOnly {{ spacing: 0px; }}
QFrame#dailySheet QCheckBox::indicator {{
    width: 15px; height: 15px;
    border: 2px solid {accent};
    border-radius: 4px;
    background-color: {faint};
}}
QFrame#dailySheet QCheckBox::indicator:hover {{ background-color: {soft}; }}
QFrame#dailySheet QCheckBox::indicator:checked {{
    background-color: {accent};
    border: 2px solid {accent};
    image: url("{check_url}");
}}
QFrame#dailySheet QCheckBox#reviewCheck {{ font-size: 10px; spacing: 5px; }}

/* ---------- دکمه‌ها ---------- */
QFrame#dailySheet QPushButton#bannerIconBtn {{
    background-color: {faint};
    color: {text};
    border: 1px solid {border_accent};
    border-radius: 7px;
    padding: 0px;
    font-size: 10px;
    font-weight: 800;
}}
QFrame#dailySheet QPushButton#bannerIconBtn:hover {{ background-color: {soft}; }}
QFrame#dailySheet QPushButton#dailyGhost {{
    background-color: {faint};
    color: {text};
    border: 1px solid {border_accent};
    border-radius: 8px;
    padding: 3px 8px;
    font-size: 10px;
    font-weight: 700;
}}
QFrame#dailySheet QPushButton#dailyGhost:hover {{ background-color: {soft}; }}
QFrame#dailySheet QPushButton#dailyPrimary {{
    background-color: {accent};
    color: #ffffff;
    border: 1px solid {accent};
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 10px;
    font-weight: 800;
}}
QFrame#dailySheet QPushButton#dailyPrimary:hover {{ background-color: {p['ACCENT_HOVER']}; }}
QFrame#dailySheet QPushButton#iconBtn,
QFrame#dailySheet QPushButton#iconBtnDanger {{
    background-color: {faint};
    color: {text};
    border: 1px solid {line};
    border-radius: 7px;
    padding: 1px;
    font-size: 11px;
}}
QFrame#dailySheet QPushButton#iconBtn:hover {{ border-color: {accent}; background-color: {soft}; }}
QFrame#dailySheet QPushButton#iconBtnDanger {{
    color: {red}; border-color: {theme.rgba(red, 0.55)}; background: transparent;
}}
QFrame#dailySheet QPushButton#iconBtnDanger:hover {{ background-color: {theme.rgba(red, 0.14)}; }}

/* ---------- تقویم ---------- */
QFrame#dailySheet QLabel#monthLabel {{ font-size: 12px; font-weight: 800; color: {text}; }}
QFrame#dailySheet QLabel#weekdayLabel {{
    color: {dim}; font-size: 9px; font-weight: 700;
}}
QFrame#dailySheet QLabel#calLegend {{ color: {dim}; font-size: 8px; }}
QFrame#dailySheet QListWidget {{
    background: transparent;
    border: none;
    outline: none;
    color: {text};
}}
QFrame#dailySheet QListWidget::item {{ background: transparent; border: none; }}
QFrame#dailySheet QFrame#activityRow {{
    background-color: {faint};
    border: 1px solid {line};
    border-radius: 9px;
}}
QFrame#dailySheet QScrollBar:vertical {{ width: 7px; background: transparent; }}
QFrame#dailySheet QScrollBar::handle:vertical {{
    background: {theme.rgba(accent, 0.45)}; border-radius: 3px; min-height: 22px;
}}
QFrame#dailySheet QScrollBar::add-line:vertical,
QFrame#dailySheet QScrollBar::sub-line:vertical {{ height: 0px; }}

/* ---------- فوتر ---------- */
QFrame#dailySheet QLabel#footerText {{
    color: {accent}; font-size: 10px; font-weight: 900;
}}
QFrame#dailySheet QFrame#footerLine {{
    background-color: {border_accent};
    border: none;
    max-height: 1px;
    min-height: 1px;
}}
"""


class ActivityDialog(QDialog):
    """افزودن/ویرایش فعالیت روزانه."""

    def __init__(self, parent, day: _dt.date, roadmaps: list[models.Roadmap],
                 activity: models.PlannedActivity | None = None):
        super().__init__(parent)
        self._activity = activity
        self.setWindowTitle(
            "ویرایش فعالیت" if activity
            else f"فعالیت جدید — {jalali.format_jalali(day, with_weekday=True)}")
        self.setMinimumWidth(430)
        self.day = day
        self.result: models.PlannedActivity | None = None

        form = QFormLayout(self)

        self.title_input = QLineEdit(activity.title if activity else "")
        self.title_input.setPlaceholderText("مثال: حل تمرین ساختمان داده")
        form.addRow("عنوان:", self.title_input)

        self.date_input = QLineEdit(
            jalali.format_jalali(activity.date if activity else day))
        self.date_input.setPlaceholderText("مثال: ۱۴۰۵/۰۸/۲۰ یا 2026-11-05")
        self.date_input.setToolTip("تاریخ شمسی (۱۴۰۵/۰۸/۲۰) یا میلادی (2026-11-05)")
        form.addRow("تاریخ:", self.date_input)

        time_row = QHBoxLayout()
        self.time_input = QLineEdit(
            jalali.to_persian_digits(activity.time) if activity and activity.time else "")
        self.time_input.setPlaceholderText("مثال: ۰۹:۳۰ (اختیاری)")
        self.duration_input = QSpinBox()
        self.duration_input.setRange(0, 600)
        self.duration_input.setSuffix(" دقیقه")
        self.duration_input.setValue(activity.duration_min if activity else 60)
        time_row.addWidget(self.time_input, 1)
        time_row.addWidget(self.duration_input)
        form.addRow("ساعت / مدت:", time_row)

        self.cat_input = QComboBox()
        for label, _ in CATS:
            self.cat_input.addItem(label)
        if activity and activity.category:
            # دسته‌های قدیمی/سفارشی که در فهرست نیستند نباید از دست بروند
            if self.cat_input.findText(activity.category) < 0:
                self.cat_input.addItem(activity.category)
            self.cat_input.setCurrentText(activity.category)
        form.addRow("دسته:", self.cat_input)

        self.rm_combo = QComboBox()
        self.rm_combo.addItem("— بدون اتصال —", ("", ""))
        for rm in roadmaps:
            self.rm_combo.addItem(f"{rm.icon} {rm.name}", (rm.id, ""))
            for p in rm.phases:
                for t in p.tasks:
                    if not t.is_done:
                        self.rm_combo.addItem(f"    ↳ {t.activity[:44]}", (rm.id, t.activity))
        if activity and activity.roadmap_id:
            current = (activity.roadmap_id, activity.task_activity)
            idx = next((i for i in range(self.rm_combo.count())
                        if tuple(self.rm_combo.itemData(i) or ()) == current), -1)
            if idx < 0:
                # تسک متصل ممکن است انجام شده یا حذف شده باشد؛ نباید اتصال پاک شود
                rm = next((r for r in roadmaps if r.id == activity.roadmap_id), None)
                rm_name = f"{rm.icon} {rm.name} • " if rm else ""
                label = f"    ↳ {activity.task_activity[:44]}" if activity.task_activity \
                    else "    ↳ (اتصال قبلی)"
                self.rm_combo.addItem(f"{label} — {rm_name}فعلی", current)
                idx = self.rm_combo.count() - 1
            self.rm_combo.setCurrentIndex(idx)
        form.addRow("اتصال به رودمپ:", self.rm_combo)

        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(60)
        self.notes_input.setPlaceholderText("یادداشت…")
        if activity:
            self.notes_input.setPlainText(activity.notes)
        form.addRow("یادداشت:", self.notes_input)

        self.done_check = QComboBox()
        self.done_check.addItems(["انجام نشده", "انجام شد ✅"])
        if activity and activity.done:
            self.done_check.setCurrentIndex(1)
        form.addRow("وضعیت:", self.done_check)

        form.addRow(dialog_buttons(self, "ذخیره", "انصراف"))

    def accept(self):
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "خطا", "عنوان خالی است.")
            self.title_input.setFocus()
            return
        raw_date = self.date_input.text().strip()
        if raw_date:
            day = jalali.parse_deadline(raw_date)
            if day is None:
                QMessageBox.warning(
                    self, "تاریخ نامعتبر",
                    "تاریخ واردشده معتبر نیست.\nمثال: ۱۴۰۵/۰۸/۲۰ یا 2026-11-05")
                self.date_input.setFocus()
                return
        else:
            day = self.day
        raw_time = self.time_input.text().strip()
        time_str = jalali.normalize_time(raw_time)
        if time_str is None:
            QMessageBox.warning(
                self, "ساعت نامعتبر",
                "ساعت واردشده معتبر نیست.\nمثال: ۰۹:۳۰ یا 18:45")
            self.time_input.setFocus()
            return
        rid, task_act = self.rm_combo.currentData() or ("", "")
        self.result = models.PlannedActivity(
            id=self._activity.id if self._activity else models._uid(),
            date=day,
            title=title,
            time=time_str,
            duration_min=self.duration_input.value(),
            category=self.cat_input.currentText(),
            roadmap_id=rid,
            task_activity=task_act,
            notes=self.notes_input.toPlainText().strip(),
            done=self.done_check.currentIndex() == 1,
        )
        super().accept()


class MoodButton(QPushButton):
    """دکمه چهره حال‌وهوا (۵ حالت) با رسم برداری هم‌رنگ تم."""

    def __init__(self, level: int, parent=None):
        super().__init__(parent)
        self.level = level
        self.setCheckable(True)
        self.setFixedSize(23, 23)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"حال‌وهوا: {MOOD_LABELS[level]}")
        self.setAccessibleName(MOOD_LABELS[level])
        self.setStyleSheet("background: transparent; border: none; padding: 0px;")

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event):
        p = theme.daily_palette()
        accent = QColor(p["ACCENT"])
        text_color = QColor(p["TEXT"])
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        rect = QRectF(2.0, 2.0, w - 4.0, h - 4.0)
        checked = self.isChecked()
        if checked:
            painter.setBrush(_with_alpha(p["ACCENT"], 0.28))
            pen = QPen(accent, 1.7)
        else:
            alpha = 0.10 if self.underMouse() else 0.0
            painter.setBrush(_with_alpha(p["ACCENT"], alpha))
            pen = QPen(accent, 1.25)
        painter.setPen(pen)
        painter.drawEllipse(rect)

        feature = accent if checked else text_color
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(feature)
        eye_r = 1.0
        painter.drawEllipse(QPointF(w * 0.36, h * 0.42), eye_r, eye_r)
        painter.drawEllipse(QPointF(w * 0.64, h * 0.42), eye_r, eye_r)
        amp = {0: -3.1, 1: -2.0, 2: 0.0, 3: 2.1, 4: 3.2}.get(self.level, 0.0)
        mouth = QPainterPath()
        cy = h * 0.60
        mouth.moveTo(w * 0.32, cy)
        mouth.quadTo(w * 0.5, cy + amp, w * 0.68, cy)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(feature, 1.25, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap))
        painter.drawPath(mouth)
        painter.end()


class WaterCupButton(QPushButton):
    """لیوان آب (۵ لیوان) با رسم برداری هم‌رنگ تم."""

    def __init__(self, index: int, parent=None):
        super().__init__(parent)
        self.index = index
        self.setCheckable(True)
        self.setFixedSize(18, 20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"لیوان {jalali.to_persian_digits(index + 1)}")
        self.setAccessibleName(f"لیوان {jalali.to_persian_digits(index + 1)}")
        self.setStyleSheet("background: transparent; border: none; padding: 0px;")

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event):
        p = theme.daily_palette()
        accent = QColor(p["ACCENT"])
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        cup = QPainterPath()
        cup.moveTo(2.5, 3.5)
        cup.lineTo(w - 2.5, 3.5)
        cup.lineTo(w - 4.5, h - 3.0)
        cup.lineTo(4.5, h - 3.0)
        cup.closeSubpath()
        if self.isChecked():
            painter.save()
            painter.setClipPath(cup)
            painter.fillRect(QRectF(0.0, h * 0.42, w, h),
                             _with_alpha(p["ACCENT"], 0.62))
            painter.restore()
        elif self.underMouse():
            painter.setBrush(_with_alpha(p["ACCENT"], 0.14))
        else:
            painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = QPen(accent, 1.35)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.drawPath(cup)
        if self.isChecked():
            painter.setPen(QPen(accent, 1.2))
            painter.drawLine(QPointF(4.2, h * 0.42), QPointF(w - 4.2, h * 0.42))
        painter.end()


class DayCell(QFrame):
    """خانه تقویم ماهانه شمسی با نقطه‌های فعالیت، هم‌تم با برگه روزانه."""

    def __init__(self, page, day: _dt.date | None):
        super().__init__()
        self.setObjectName("dayCell")
        self.page = page
        self.day = day
        self.setMinimumSize(28, 34)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(3, 2, 3, 2)
        lay.setSpacing(0)
        top = QHBoxLayout()
        top.setSpacing(1)
        self.num_label = QLabel()
        self.num_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.dots_label = QLabel("")
        self.dots_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.num_label)
        top.addStretch()
        top.addWidget(self.dots_label)
        self.info_label = QLabel("")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(top)
        lay.addWidget(self.info_label)
        lay.addStretch()

    def _style(self, selected: bool = False):
        if self.day is None:
            self.setStyleSheet("QFrame#dayCell { background: transparent; border: none; }")
            return
        p = theme.daily_palette()
        is_today = self.day == _dt.date.today()
        if selected:
            border = f"2px solid {p['ACCENT']}"
            bg = theme.rgba(p["ACCENT"], 0.24)
        elif is_today:
            border = f"2px solid {p['ACCENT_2']}"
            bg = theme.rgba(p["ACCENT_2"], 0.18)
        else:
            border = f"1px solid {theme.rgba(p['BORDER'], 0.95)}"
            bg = theme.rgba(p["BG_CARD"], 0.55)
        self.setStyleSheet(
            f"QFrame#dayCell {{ background: {bg}; border: {border}; border-radius: 8px; }}")

    def update_content(self, activities: list, current_jy: int, current_jm: int):
        if self.day is None:
            self.setVisible(False)
            return
        self.setVisible(True)
        p = theme.daily_palette()
        jy, jm, jd = jalali.date_to_jalali(self.day)
        other = (jy, jm) != (current_jy, current_jm)
        fg = p["TEXT_DIM"] if other else p["TEXT"]
        weight = "600" if other else "800"
        self.num_label.setText(
            f"<span style='color:{fg}; font-size:11px; font-weight:{weight}'>"
            f"{jalali.to_persian_digits(jd)}</span>")
        self.num_label.setTextFormat(Qt.TextFormat.RichText)

        dots = ""
        seen = set()
        for a in activities[:3]:
            color = CAT_COLORS.get(a.category, p["TEXT_DIM"])
            if color in seen:
                continue
            seen.add(color)
            dots += f"<span style='color:{color}; font-size:8px'>●</span>"
        self.dots_label.setText(dots)
        self.dots_label.setTextFormat(Qt.TextFormat.RichText)

        self.info_label.setStyleSheet(
            f"color:{p['TEXT_DIM']}; font-size:8px; background:transparent;")
        if activities:
            done = sum(1 for a in activities if a.done)
            mins = sum(a.duration_min for a in activities)
            self.info_label.setText(jalali.to_persian_digits(f"{done}/{len(activities)}"))
            self.info_label.setToolTip(f"{len(activities)} فعالیت — {mins} دقیقه")
        else:
            self.info_label.setText("")
            self.info_label.setToolTip("")
        self._style(selected=(self.day == self.page.selected_day))

    def mousePressEvent(self, event):
        if self.day:
            self.page.select_day(self.day)
        super().mousePressEvent(event)


class DailyHeader(QWidget):
    """هدر برگه روزانه: عنوان + زیرعنوان + کپسول تاریخ (سازگار با header.title_label)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(0)
        self.title_label = QLabel("📅 پلنر روزانه")
        self.title_label.setObjectName("dailyTitle")
        self.sub_label = QLabel("برنامه  •  تمرکز  •  دستاورد")
        self.sub_label.setObjectName("dailySubtitle")
        text_col.addWidget(self.title_label)
        text_col.addWidget(self.sub_label)
        lay.addLayout(text_col)
        lay.addStretch(1)

        self.date_capsule = QFrame()
        self.date_capsule.setObjectName("dateCapsule")
        cap_lay = QHBoxLayout(self.date_capsule)
        cap_lay.setContentsMargins(9, 4, 9, 4)
        cap_lay.setSpacing(5)
        cal_icon = QLabel("📅")
        cal_icon.setStyleSheet("font-size: 12px; background: transparent;")
        cap_lay.addWidget(cal_icon)
        prefix = QLabel("تاریخ:")
        prefix.setObjectName("dateLabel")
        cap_lay.addWidget(prefix)
        self.date_label = QLabel("")
        self.date_label.setObjectName("dateValue")
        cap_lay.addWidget(self.date_label)
        lay.addWidget(self.date_capsule)


class DailyPlanPage(QWidget):
    """پلنر روزانه: برگه Daily Planner با تم فعال + تقویم شمسی و فعالیت‌های روز."""

    RAIL_W = 300
    TOP_ROW_H = 128
    BOTTOM_ROW_H = 96

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        today = _dt.date.today()
        self.view_jy, self.view_jm, _ = jalali.date_to_jalali(today)
        self.selected_day: _dt.date = today
        self.cells: list[DayCell] = []
        self.plan: models.DailyPlan | None = None
        self._persisted = False
        self._loading = False
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(350)
        self._save_timer.timeout.connect(self.flush_pending)
        self._build()
        self.refresh()

    # ------------------------------------------------------------ UI

    def _card_icon(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("cardIcon")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setFixedSize(22, 22)
        return lbl

    def _card_title_row(self, icon: str, title: str):
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(self._card_icon(icon))
        lbl = QLabel(title)
        lbl.setObjectName("cardTitle")
        row.addWidget(lbl)
        row.addStretch(1)
        return row, lbl

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(0)

        self.sheet = QFrame()
        self.sheet.setObjectName("dailySheet")
        self.sheet.setStyleSheet(_daily_qss())
        self.sheet.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        pal = self.sheet.palette()
        pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(theme.daily_palette()["TEXT_DIM"]))
        self.sheet.setPalette(pal)
        self.sheet.setAccessibleName("پلنر روزانه")
        sheet_lay = QVBoxLayout(self.sheet)
        sheet_lay.setContentsMargins(12, 9, 12, 8)
        sheet_lay.setSpacing(8)

        self.header = DailyHeader()
        sheet_lay.addWidget(self.header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(10)
        self._build_rail(body)
        self._build_board(body)
        sheet_lay.addLayout(body, 1)

        # فوتر: «فردای بهتر» بین دو خط افقی
        self.footer = QWidget()
        f_lay = QHBoxLayout(self.footer)
        f_lay.setContentsMargins(0, 0, 0, 0)
        f_lay.setSpacing(10)
        line1 = QFrame()
        line1.setObjectName("footerLine")
        line1.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        line2 = QFrame()
        line2.setObjectName("footerLine")
        line2.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.footer_label = QLabel("فردای بهتر")
        self.footer_label.setObjectName("footerText")
        self.footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f_lay.addWidget(line1)
        f_lay.addWidget(self.footer_label)
        f_lay.addWidget(line2)
        sheet_lay.addWidget(self.footer)

        outer.addWidget(self.sheet, 1)
        self._init_grid()

    def _build_rail(self, body: QHBoxLayout):
        """ستون راست: تقویم شمسی + فعالیت‌های روز انتخاب‌شده."""
        rail = QWidget()
        rail.setFixedWidth(self.RAIL_W)
        rail.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        rail_lay = QVBoxLayout(rail)
        rail_lay.setContentsMargins(0, 0, 0, 0)
        rail_lay.setSpacing(8)

        # ---- کارت تقویم
        self.calendar_card = QFrame()
        self.calendar_card.setObjectName("calendarCard")
        self.calendar_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        cal_lay = QVBoxLayout(self.calendar_card)
        cal_lay.setContentsMargins(9, 7, 9, 7)
        cal_lay.setSpacing(5)

        nav = QHBoxLayout()
        nav.setContentsMargins(0, 0, 0, 0)
        nav.setSpacing(3)
        self.btn_prev = QPushButton("▶")
        self.btn_prev.setObjectName("bannerIconBtn")
        self.btn_prev.setFixedSize(30, 23)
        self.btn_prev.setToolTip("ماه قبل")
        self.btn_prev.setAccessibleName("ماه قبل")
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.clicked.connect(lambda: self.change_month(-1))

        self.month_label = QLabel()
        self.month_label.setObjectName("monthLabel")
        self.month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_next = QPushButton("◀")
        self.btn_next.setObjectName("bannerIconBtn")
        self.btn_next.setFixedSize(30, 23)
        self.btn_next.setToolTip("ماه بعد")
        self.btn_next.setAccessibleName("ماه بعد")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.clicked.connect(lambda: self.change_month(1))

        self.btn_today = QPushButton("امروز")
        self.btn_today.setObjectName("dailyGhost")
        self.btn_today.setFixedHeight(23)
        self.btn_today.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_today.clicked.connect(self.go_today)

        nav.addWidget(self.btn_prev)
        nav.addWidget(self.month_label, 1)
        nav.addWidget(self.btn_next)
        nav.addWidget(self.btn_today)
        cal_lay.addLayout(nav)

        weekdays = QHBoxLayout()
        weekdays.setContentsMargins(0, 0, 0, 0)
        weekdays.setSpacing(2)
        for name in ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]:
            lbl = QLabel(name)
            lbl.setObjectName("weekdayLabel")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            lbl.setMinimumWidth(0)
            weekdays.addWidget(lbl)
        cal_lay.addLayout(weekdays)

        self.grid_holder = QGridLayout()
        self.grid_holder.setContentsMargins(0, 0, 0, 0)
        self.grid_holder.setSpacing(3)
        for c in range(7):
            self.grid_holder.setColumnStretch(c, 1)
        cal_lay.addLayout(self.grid_holder, 1)

        legend = QGridLayout()
        legend.setContentsMargins(0, 0, 0, 0)
        legend.setHorizontalSpacing(4)
        legend.setVerticalSpacing(1)
        for idx, (label, color) in enumerate(CATS):
            dot = QLabel(f"<span style='color:{color}'>●</span> {html.escape(label)}")
            dot.setTextFormat(Qt.TextFormat.RichText)
            dot.setObjectName("calLegend")
            legend.addWidget(dot, idx // 3, idx % 3)
        cal_lay.addLayout(legend)

        # ---- کارت روز انتخاب‌شده و فعالیت‌ها
        self.day_card = QFrame()
        self.day_card.setObjectName("dayCard")
        self.day_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        day_lay = QVBoxLayout(self.day_card)
        day_lay.setContentsMargins(9, 7, 9, 7)
        day_lay.setSpacing(3)

        self.day_title = QLabel()
        self.day_title.setObjectName("cardTitle")
        self.day_title.setWordWrap(True)
        day_lay.addWidget(self.day_title)

        self.day_stats = QLabel()
        self.day_stats.setWordWrap(True)
        p = theme.daily_palette()
        self.day_stats.setStyleSheet(
            f"color:{p['TEXT_DIM']}; font-size:9px; background:transparent;")
        day_lay.addWidget(self.day_stats)

        self.day_list = AutoHeightList()
        self.day_list.setSpacing(3)
        self.day_list.setMinimumHeight(42)
        day_lay.addWidget(self.day_list, 1)

        quick_row = QHBoxLayout()
        quick_row.setContentsMargins(0, 0, 0, 0)
        quick_row.setSpacing(5)
        self.btn_add = QPushButton("➕ فعالیت")
        self.btn_add.setObjectName("dailyPrimary")
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self.add_activity)
        self.btn_copy_prev = QPushButton("📋 دیروز")
        self.btn_copy_prev.setObjectName("dailyGhost")
        self.btn_copy_prev.setToolTip("کپی فعالیت‌های روز قبل")
        self.btn_copy_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_copy_prev.clicked.connect(self.copy_from_previous_day)
        quick_row.addWidget(self.btn_add, 1)
        quick_row.addWidget(self.btn_copy_prev)
        day_lay.addLayout(quick_row)

        rail_lay.addWidget(self.calendar_card, 5)
        rail_lay.addWidget(self.day_card, 4)
        body.addWidget(rail)

    def _build_board(self, body: QHBoxLayout):
        """بخش اصلی: کارت‌های طرح Daily Planner (اهداف، اولویت، حال‌وهوا، آب، کارها، زمان‌بندی، یادداشت، مرور)."""
        main = QWidget()
        main.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_lay = QVBoxLayout(main)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(8)

        # ---------- ردیف بالا
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(8)

        goals_card = QFrame()
        goals_card.setObjectName("dailyCard")
        goals_card.setFixedHeight(self.TOP_ROW_H)
        g_lay = QVBoxLayout(goals_card)
        g_lay.setContentsMargins(10, 7, 10, 7)
        g_lay.setSpacing(3)
        g_row, self.goals_title = self._card_title_row("🎯", "۳ هدف برتر")
        g_lay.addLayout(g_row)
        self.goal_fields: list[QLineEdit] = []
        self.goal_num_labels: list[QLabel] = []
        for i in range(models.DAILY_GOALS):
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(6)
            num = QLabel(jalali.to_persian_digits(i + 1))
            num.setObjectName("goalNum")
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num.setFixedSize(20, 20)
            edit = QLineEdit()
            edit.setObjectName("goalEdit")
            edit.setFixedHeight(23)
            edit.setMaxLength(80)
            edit.setPlaceholderText("هدف اول…" if i == 0 else "هدف…")
            edit.setToolTip(f"هدف برتر {jalali.to_persian_digits(i + 1)}")
            edit.textChanged.connect(lambda text, idx=i: self._on_goal_changed(idx, text))
            row.addWidget(num)
            row.addWidget(edit, 1)
            g_lay.addLayout(row, 1)
            self.goal_fields.append(edit)
            self.goal_num_labels.append(num)
        top.addWidget(goals_card, 5)

        prio_card = QFrame()
        prio_card.setObjectName("dailyCard")
        prio_card.setFixedHeight(self.TOP_ROW_H)
        p_lay = QVBoxLayout(prio_card)
        p_lay.setContentsMargins(9, 7, 9, 6)
        p_lay.setSpacing(2)
        p_row, self.priority_title = self._card_title_row("⭐", "اولویت")
        p_lay.addLayout(p_row)
        self.priority_checks: list[QCheckBox] = []
        for i, label in enumerate(PRIORITY_LABELS):
            cb = QCheckBox(label)
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            cb.setToolTip(f"اولویت {label}")
            cb.toggled.connect(lambda checked, idx=i: self._on_priority_toggled(idx, checked))
            p_lay.addWidget(cb, 1)
            self.priority_checks.append(cb)
        top.addWidget(prio_card, 2)

        right_col = QWidget()
        right_lay = QVBoxLayout(right_col)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(8)

        mood_card = QFrame()
        mood_card.setObjectName("dailyCard")
        mood_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        m_lay = QVBoxLayout(mood_card)
        m_lay.setContentsMargins(9, 5, 9, 4)
        m_lay.setSpacing(2)
        m_row, self.mood_title = self._card_title_row("😊", "حال‌وهوا")
        m_lay.addLayout(m_row)
        mood_row = QHBoxLayout()
        mood_row.setContentsMargins(0, 0, 0, 0)
        mood_row.setSpacing(2)
        self.mood_buttons: list[MoodButton] = []
        for level in range(models.DAILY_MOOD_MAX):
            btn = MoodButton(level)
            btn.clicked.connect(lambda _checked=False, lvl=level: self._on_mood_clicked(lvl))
            mood_row.addWidget(btn)
            self.mood_buttons.append(btn)
        mood_row.addStretch(1)
        m_lay.addLayout(mood_row)
        right_lay.addWidget(mood_card, 1)

        water_card = QFrame()
        water_card.setObjectName("dailyCard")
        water_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        w_lay = QVBoxLayout(water_card)
        w_lay.setContentsMargins(9, 5, 9, 4)
        w_lay.setSpacing(2)
        w_row, self.water_title = self._card_title_row("💧", "آب")
        w_lay.addLayout(w_row)
        water_row = QHBoxLayout()
        water_row.setContentsMargins(0, 0, 0, 0)
        water_row.setSpacing(5)
        self.water_buttons: list[WaterCupButton] = []
        for idx in range(models.DAILY_WATER_MAX):
            btn = WaterCupButton(idx)
            btn.clicked.connect(lambda _checked=False, i=idx: self._on_water_clicked(i))
            water_row.addWidget(btn)
            self.water_buttons.append(btn)
        water_row.addStretch(1)
        w_lay.addLayout(water_row)
        right_lay.addWidget(water_card, 1)

        top.addWidget(right_col, 3)
        main_lay.addLayout(top)

        # ---------- ردیف میانی: کارهای امروز + زمان‌بندی
        mid = QHBoxLayout()
        mid.setContentsMargins(0, 0, 0, 0)
        mid.setSpacing(8)

        self.todo_card = QFrame()
        self.todo_card.setObjectName("dailyCard")
        self.todo_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        t_lay = QVBoxLayout(self.todo_card)
        t_lay.setContentsMargins(10, 7, 10, 7)
        t_lay.setSpacing(3)
        t_row, self.todo_title = self._card_title_row("✅", "کارهای امروز")
        t_lay.addLayout(t_row)
        self.todo_checks: list[QCheckBox] = []
        self.todo_fields: list[QLineEdit] = []
        for i in range(models.DAILY_TODO_ROWS):
            row_w = QWidget()
            row_lay = QHBoxLayout(row_w)
            row_lay.setContentsMargins(0, 0, 0, 0)
            row_lay.setSpacing(5)
            cb = QCheckBox()
            cb.setObjectName("checkOnly")
            cb.setFixedSize(15, 15)
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            cb.setToolTip(f"انجام کار {jalali.to_persian_digits(i + 1)}")
            cb.toggled.connect(lambda checked, idx=i: self._on_todo_done_changed(idx, checked))
            edit = QLineEdit()
            edit.setObjectName("lineEdit")
            edit.setFixedHeight(20)
            edit.setMaxLength(90)
            if i == 0:
                edit.setPlaceholderText("کار امروز…")
            edit.setToolTip(f"کار امروز {jalali.to_persian_digits(i + 1)}")
            edit.textChanged.connect(lambda text, idx=i: self._on_todo_text_changed(idx, text))
            row_lay.addWidget(cb, 0, Qt.AlignmentFlag.AlignVCenter)
            row_lay.addWidget(edit, 1, Qt.AlignmentFlag.AlignVCenter)
            t_lay.addWidget(row_w, 1)
            self.todo_checks.append(cb)
            self.todo_fields.append(edit)
        mid.addWidget(self.todo_card, 1)

        self.schedule_card = QFrame()
        self.schedule_card.setObjectName("dailyCard")
        self.schedule_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        s_lay = QVBoxLayout(self.schedule_card)
        s_lay.setContentsMargins(10, 7, 10, 7)
        s_lay.setSpacing(3)
        s_row, self.schedule_title = self._card_title_row("⏰", "زمان‌بندی")
        s_lay.addLayout(s_row)
        self.schedule_fields: list[QLineEdit] = []
        self.schedule_times: list[QLabel] = []
        s_rows = QVBoxLayout()
        s_rows.setContentsMargins(0, 0, 0, 0)
        s_rows.setSpacing(0)
        for i in range(models.DAILY_SCHEDULE_SLOTS):
            hour = models.DAILY_SCHEDULE_START + i
            row_w = QWidget()
            row_lay = QHBoxLayout(row_w)
            row_lay.setContentsMargins(0, 0, 0, 0)
            row_lay.setSpacing(4)
            time_lbl = QLabel(jalali.to_persian_digits(f"{hour:02d}:00") + " –")
            time_lbl.setObjectName("scheduleTime")
            time_lbl.setFixedWidth(46)
            time_lbl.setAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            time_lbl.setStyleSheet(
                f"color:{theme.daily_palette()['TEXT']}; font-size:10px;"
                "font-weight:700; background:transparent;")
            edit = QLineEdit()
            edit.setObjectName("lineEdit")
            edit.setFixedHeight(17)
            edit.setMaxLength(90)
            edit.setToolTip(f"برنامه ساعت {jalali.to_persian_digits(f'{hour:02d}:00')}")
            edit.textChanged.connect(
                lambda text, idx=i: self._on_schedule_changed(idx, text))
            row_lay.addWidget(time_lbl)
            row_lay.addWidget(edit, 1)
            s_rows.addWidget(row_w, 1)
            self.schedule_times.append(time_lbl)
            self.schedule_fields.append(edit)
        s_lay.addLayout(s_rows, 1)
        mid.addWidget(self.schedule_card, 1)
        main_lay.addLayout(mid, 1)

        # ---------- ردیف پایین: یادداشت + مرور پایان روز
        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(8)

        self.notes_card = QFrame()
        self.notes_card.setObjectName("dailyCard")
        self.notes_card.setFixedHeight(self.BOTTOM_ROW_H)
        n_lay = QVBoxLayout(self.notes_card)
        n_lay.setContentsMargins(10, 6, 10, 6)
        n_lay.setSpacing(3)
        n_row, self.notes_title = self._card_title_row("📝", "یادداشت")
        n_lay.addLayout(n_row)
        self.notes_edit = QTextEdit()
        self.notes_edit.setObjectName("notesEdit")
        self.notes_edit.setAcceptRichText(False)
        self.notes_edit.setPlaceholderText("یادداشت‌های امروز…")
        self.notes_edit.setTabChangesFocus(True)
        self.notes_edit.textChanged.connect(self._on_notes_changed)
        n_lay.addWidget(self.notes_edit, 1)
        bottom.addWidget(self.notes_card, 5)

        self.review_card = QFrame()
        self.review_card.setObjectName("dailyCard")
        self.review_card.setFixedHeight(self.BOTTOM_ROW_H)
        r_lay = QVBoxLayout(self.review_card)
        r_lay.setContentsMargins(10, 6, 10, 5)
        r_lay.setSpacing(2)
        r_row, self.review_title = self._card_title_row("🔁", "مرور پایان روز")
        r_lay.addLayout(r_row)
        self.review_checks: list[QCheckBox] = []
        for i, question in enumerate(REVIEW_QUESTIONS):
            cb = QCheckBox(question)
            cb.setObjectName("reviewCheck")
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            cb.toggled.connect(lambda checked, idx=i: self._on_review_toggled(idx, checked))
            r_lay.addWidget(cb)
            self.review_checks.append(cb)
        bottom.addWidget(self.review_card, 4)
        main_lay.addLayout(bottom)

        body.addWidget(main, 1)

    def _init_grid(self):
        """ساخت ۴۲ خانه تقویم (۶ هفته)."""
        self.cells = []
        for i in range(42):
            cell = DayCell(self, None)
            self.cells.append(cell)
            self.grid_holder.addWidget(cell, i // 7, i % 7)
        for r in range(6):
            self.grid_holder.setRowStretch(r, 1)


    # ------------------------------------------------------------ ناوبری ماه/روز

    def change_month(self, delta: int):
        jm = self.view_jm + delta
        jy = self.view_jy
        if jm > 12:
            jm = 1
            jy += 1
        elif jm < 1:
            jm = 12
            jy -= 1
        # روز انتخاب‌شده هم به ماه جدید منتقل شود تا پلنر و افزودن فعالیت
        # روی ماه دیدنی باشد
        sel_jy, sel_jm, _ = jalali.date_to_jalali(self.selected_day)
        if (sel_jy, sel_jm) != (jy, jm):
            self.flush_pending()
            self.selected_day = jalali.jalali_to_date(jy, jm, 1)
        self.view_jy, self.view_jm = jy, jm
        self.refresh()

    def go_today(self):
        today = _dt.date.today()
        if today != self.selected_day:
            self.flush_pending()
        self.view_jy, self.view_jm, _ = jalali.date_to_jalali(today)
        self.selected_day = today
        self.refresh()

    def select_day(self, day: _dt.date):
        if day != self.selected_day:
            self.flush_pending()
        self.selected_day = day
        jy, jm, _ = jalali.date_to_jalali(day)
        if (jy, jm) != (self.view_jy, self.view_jm):
            self.view_jy, self.view_jm = jy, jm
        self.refresh()

    # ------------------------------------------------------------ هم‌گام‌سازی پلن روز

    def _sync_plan_from_store(self):
        """انتخاب پلن روز درست؛ همگام با بازیابی بکاپ/ریست استور."""
        stored = self.store.daily_plans.get(models.DailyPlan.key_for(self.selected_day))
        same_day = self.plan is not None and self.plan.date == self.selected_day
        if not same_day:
            if stored is not None:
                self.plan = stored
                self._persisted = True
            else:
                self.plan = models.DailyPlan(date=self.selected_day)
                self._persisted = False
            self._load_widgets_from_plan()
            return
        if stored is self.plan:
            return
        if stored is not None:
            self.plan = stored
            self._persisted = True
            self._load_widgets_from_plan()
        elif self._persisted:
            self.plan = models.DailyPlan(date=self.selected_day)
            self._persisted = False
            self._load_widgets_from_plan()

    def _load_widgets_from_plan(self):
        if self.plan is None:
            return
        self._loading = True
        try:
            p = self.plan
            for i, field in enumerate(self.goal_fields):
                field.setText(p.goals[i])
                field.setCursorPosition(0)
            for i, cb in enumerate(self.priority_checks):
                cb.setChecked(p.priorities[i])
            self._sync_mood_water()
            for i in range(models.DAILY_TODO_ROWS):
                todo = p.todos[i]
                self.todo_checks[i].setChecked(todo.done)
                self.todo_fields[i].setText(todo.text)
                self.todo_fields[i].setCursorPosition(0)
            for i, field in enumerate(self.schedule_fields):
                field.setText(p.schedule[i])
                field.setCursorPosition(0)
            self.notes_edit.setPlainText(p.notes)
            for i, cb in enumerate(self.review_checks):
                cb.setChecked(p.review[i])
        finally:
            self._loading = False

    def _sync_mood_water(self):
        mood = self.plan.mood if self.plan is not None else -1
        water = self.plan.water if self.plan is not None else 0
        for i, btn in enumerate(self.mood_buttons):
            btn.setChecked(i == mood)
            btn.update()
        for i, btn in enumerate(self.water_buttons):
            btn.setChecked(i < water)
            btn.update()

    def _touch(self):
        if self.plan is None:
            return
        self.store.set_daily_plan(self.plan)
        self._persisted = True
        self._save_timer.start()

    def flush_pending(self):
        """ذخیره فوری تغییرات معلق روی دیسک (قبل از سوییچ روز/بستن/تعویض تم)."""
        if self._save_timer.isActive():
            self._save_timer.stop()
            self.store.save()

    def hideEvent(self, event):
        self.flush_pending()
        super().hideEvent(event)

    # ------------------------------------------------------------ ورودی‌های پلن روز

    def _on_goal_changed(self, idx: int, text: str):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.goals):
            self.plan.goals[idx] = text
            self._touch()

    def _on_priority_toggled(self, idx: int, checked: bool):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.priorities):
            self.plan.priorities[idx] = bool(checked)
            self._touch()

    def _on_mood_clicked(self, level: int):
        if self._loading or self.plan is None:
            return
        self.plan.mood = level if 0 <= level < models.DAILY_MOOD_MAX else -1
        self._sync_mood_water()
        self._touch()

    def _on_water_clicked(self, idx: int):
        if self._loading or self.plan is None:
            return
        current = self.plan.water
        new_value = idx if current == idx + 1 else idx + 1
        self.plan.water = max(0, min(models.DAILY_WATER_MAX, new_value))
        self._sync_mood_water()
        self._touch()

    def _on_todo_text_changed(self, idx: int, text: str):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.todos):
            self.plan.todos[idx].text = text
            self._touch()

    def _on_todo_done_changed(self, idx: int, checked: bool):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.todos):
            self.plan.todos[idx].done = bool(checked)
            self._touch()

    def _on_schedule_changed(self, idx: int, text: str):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.schedule):
            self.plan.schedule[idx] = text
            self._touch()

    def _on_notes_changed(self):
        if self._loading or self.plan is None:
            return
        self.plan.notes = self.notes_edit.toPlainText()
        self._touch()

    def _on_review_toggled(self, idx: int, checked: bool):
        if self._loading or self.plan is None:
            return
        if 0 <= idx < len(self.plan.review):
            self.plan.review[idx] = bool(checked)
            self._touch()

    # ------------------------------------------------------------ رفرش

    def refresh(self):
        self._sync_plan_from_store()
        self.header.date_label.setText(jalali.format_jalali(self.selected_day))
        self.refresh_calendar()
        self.refresh_day_panel()

    def refresh_calendar(self):
        """گرید ۴۲ خانه‌ای حول ماه جلالی جاری نما."""
        self.month_label.setText(
            f"{jalali.PERSIAN_MONTHS[self.view_jm - 1]} {jalali.to_persian_digits(self.view_jy)}")

        first = jalali.jalali_to_date(self.view_jy, self.view_jm, 1)
        # شنبه‌محور: شنبه=۰ … جمعه=۶ ← offset = (weekday + 2) % 7
        offset = (first.weekday() + 2) % 7
        start = first - _dt.timedelta(days=offset)

        month_map = self.store.planned_in_month_range(start, start + _dt.timedelta(days=42))
        for i, cell in enumerate(self.cells):
            day = start + _dt.timedelta(days=i)
            cell.day = day
            cell.update_content(month_map.get(day, []), self.view_jy, self.view_jm)

    def refresh_day_panel(self):
        day = self.selected_day
        self.day_title.setText(jalali.format_jalali(day, with_weekday=True))
        activities = self.store.planned_for(day)
        stats = self.store.planned_stats(day)
        hours, rem = divmod(stats["minutes"], 60)
        if hours:
            total_text = f"{jalali.to_persian_digits(hours)} ساعت {jalali.to_persian_digits(rem)} دقیقه"
        else:
            total_text = f"{jalali.to_persian_digits(rem)} دقیقه"
        self.day_stats.setText(
            f"⏱ {total_text}  •  "
            f"✅ {jalali.to_persian_digits(stats['done'])} از "
            f"{jalali.to_persian_digits(stats['total'])} انجام شده"
            + (f"  •  📊 {jalali.to_persian_digits(int(round(stats['progress'])))}٪"
               if stats["total"] else ""))

        # تایم‌لاین ردیف‌های واقعی (ارتفاع هر ردیف با عرض واقعی لیست بازمحاسبه می‌شود)
        self.day_list.clear()
        for a in activities:
            item = QListWidgetItem()
            widget = self._activity_row(a)
            self.day_list.add_widget_row(item, widget)
        if not activities:
            item = QListWidgetItem("این روز خالیه — یه فعالیت اضافه کن 📅")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setSizeHint(QSize(0, 56))
            item.setForeground(QColor(theme.daily_palette()["TEXT_DIM"]))
            self.day_list.addItem(item)

    def _activity_row(self, a: models.PlannedActivity) -> QFrame:
        p = theme.daily_palette()
        dim = p["TEXT_DIM"]
        widget = QFrame()
        widget.setObjectName("activityRow")
        lay = QHBoxLayout(widget)
        lay.setContentsMargins(7, 5, 7, 5)
        lay.setSpacing(3)

        color = CAT_COLORS.get(a.category, dim)

        col = QVBoxLayout()
        col.setSpacing(1)
        title_text = html.escape(a.title)
        if a.done:
            title_bits = (f"<span style='color:{color}; font-size:12px'>●</span> "
                          f"<s style='color:{dim}'><b>{title_text}</b></s>")
        else:
            title_bits = (f"<span style='color:{color}; font-size:12px'>●</span> "
                          f"<b>{title_text}</b>")
        if a.category:
            title_bits += (f"  <span style='color:{dim}; font-size:9px'>"
                           f"— {html.escape(a.category)}</span>")
        title = QLabel(title_bits)
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setWordWrap(True)
        title.setStyleSheet(f"background:transparent; color:{p['TEXT']};")
        time_str = (f"⏰ {jalali.to_persian_digits(a.time)}" if a.time else "بدون ساعت")
        dur = (f" • {jalali.to_persian_digits(a.duration_min)} دقیقه"
               if a.duration_min else "")
        meta_bits = [time_str + dur]
        if a.notes:
            meta_bits.append(f"📝 {html.escape(a.notes[:60])}")
        if a.task_activity:
            meta_bits.append(f"🗺 {html.escape(a.task_activity[:40])}")
        meta = QLabel("  •  ".join(meta_bits))
        meta.setTextFormat(Qt.TextFormat.PlainText)
        meta.setStyleSheet(f"color: {dim}; font-size: 9px; background:transparent;")
        meta.setWordWrap(True)
        col.addWidget(title)
        col.addWidget(meta)

        lay.addLayout(col, 1)

        done_btn = QPushButton("✅" if a.done else "⬜")
        done_btn.setObjectName("iconBtn")
        done_btn.setFixedSize(26, 24)
        done_btn.setToolTip("تغییر وضعیت انجام")
        done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        done_btn.clicked.connect(lambda _, act=a: self.toggle_done(act))
        edit_btn = QPushButton("✏️")
        edit_btn.setObjectName("iconBtn")
        edit_btn.setFixedSize(26, 24)
        edit_btn.setToolTip("ویرایش فعالیت")
        edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_btn.clicked.connect(lambda _, act=a: self.edit_activity(act))
        del_btn = QPushButton("🗑")
        del_btn.setObjectName("iconBtnDanger")
        del_btn.setFixedSize(26, 24)
        del_btn.setToolTip("حذف فعالیت")
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.clicked.connect(lambda _, act=a: self.delete_activity(act))
        lay.addWidget(done_btn, 0, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(edit_btn, 0, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(del_btn, 0, Qt.AlignmentFlag.AlignTop)
        return widget

    # ------------------------------------------------------------ اکشن‌ها

    def add_activity(self):
        dlg = ActivityDialog(self, self.selected_day, self.store.roadmaps)
        if dlg.exec() and dlg.result:
            self.store.add_planned(dlg.result)
            self.store.save()
            if dlg.result.date != self.selected_day:
                self.selected_day = dlg.result.date
                jy, jm, _ = jalali.date_to_jalali(self.selected_day)
                self.view_jy, self.view_jm = jy, jm
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("فعالیت به برنامه اضافه شد 📅")

    def edit_activity(self, activity: models.PlannedActivity):
        dlg = ActivityDialog(self, activity.date, self.store.roadmaps, activity=activity)
        if dlg.exec() and dlg.result:
            try:
                idx = self.store.planned.index(activity)
            except ValueError:
                # فعالیت دیگر در لیست نیست (مثلاً بعد از رفرش/بازیابی)
                self.refresh()
                return
            dlg.result.id = activity.id
            self.store.planned[idx] = dlg.result
            self.store.save()
            self.selected_day = dlg.result.date
            jy, jm, _ = jalali.date_to_jalali(self.selected_day)
            self.view_jy, self.view_jm = jy, jm
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("فعالیت ویرایش شد ✏️")

    def toggle_done(self, activity: models.PlannedActivity):
        activity.done = not activity.done
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        if activity.done:
            self.window.toast.show_message("آفرین! یک قدم جلو رفتیم 💪")

    def delete_activity(self, activity: models.PlannedActivity):
        if QMessageBox.question(self, "حذف فعالیت",
                                f"«{activity.title}» حذف شود؟") == QMessageBox.StandardButton.Yes:
            self.store.remove_planned(activity.id)
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("فعالیت حذف شد 🗑")

    def copy_from_previous_day(self):
        prev = self.selected_day - _dt.timedelta(days=1)
        prev_items = self.store.planned_for(prev)
        if not prev_items:
            self.window.toast.show_message("روز قبل فعالیتی نداری", success=False)
            return
        for a in prev_items:
            copy = models.PlannedActivity(
                date=self.selected_day, title=a.title, time=a.time,
                duration_min=a.duration_min, category=a.category,
                roadmap_id=a.roadmap_id, task_activity=a.task_activity,
                notes=a.notes, done=False,
            )
            self.store.add_planned(copy)
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        self.window.toast.show_message(
            f"{jalali.to_persian_digits(len(prev_items))} فعالیت از روز قبل کپی شد 📋")



