"""صفحه مطالعه — ثبت دستی جلسات مطالعه (چی خوندم و چقدر) + تاریخچه و آمار."""
from __future__ import annotations

import datetime as _dt
import html

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QFrame,
    QHBoxLayout, QLabel, QLineEdit, QListWidgetItem, QMessageBox, QPushButton,
    QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)

from ..core import jalali, models
from . import theme
from .widgets import AutoHeightList, KpiCard, SectionHeader, dialog_buttons, make_card

STUDY_CATS = [
    ("📚 درس", "#4f8cff"),
    ("💻 پروژه", "#7c5cff"),
    ("🗣 زبان", "#00d4aa"),
    ("📰 مقاله/کتاب", "#e879f9"),
    ("📌 دیگر", "#8b91a8"),
]
STUDY_CAT_COLORS = dict(STUDY_CATS)


def _fa(text) -> str:
    return jalali.to_persian_digits(str(text))


def _fmt_minutes(minutes: int) -> str:
    days, rem = divmod(int(minutes), 24 * 60)
    hours, mins = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f"{_fa(days)} روز")
    if hours:
        parts.append(f"{_fa(hours)} ساعت")
    if mins or not parts:
        parts.append(f"{_fa(mins)} دقیقه")
    return " و ".join(parts)


def _fmt_compact(minutes: int) -> str:
    """فرمت فشرده برای کارت‌های KPI تا در عرض کم صفحه سرریز نکند."""
    minutes = max(0, int(minutes))
    days, rem = divmod(minutes, 24 * 60)
    hours, mins = divmod(rem, 60)
    if days:
        return f"{_fa(days)} روز" + (f" و {_fa(hours)} ساعت" if hours else "")
    if hours and mins:
        return f"{_fa(f'{hours}:{mins:02d}')} ساعت"
    if hours:
        return f"{_fa(hours)} ساعت"
    return f"{_fa(mins)} دقیقه"


class StudyLogDialog(QDialog):
    """ثبت/ویرایش یک جلسه مطالعه."""

    def __init__(self, parent, log: models.StudyLog | None = None):
        super().__init__(parent)
        self._log = log
        self.setWindowTitle("ویرایش جلسه مطالعه" if log else "ثبت جلسه مطالعه")
        self.setMinimumWidth(440)
        self.result: models.StudyLog | None = None

        form = QFormLayout(self)

        self.topic_input = QLineEdit(log.topic if log else "")
        self.topic_input.setPlaceholderText("مثال: فصل ۳ کتاب ساختمان داده — درخت‌ها")
        form.addRow("چی خوندم:", self.topic_input)

        self.cat_input = QComboBox()
        self.cat_input.setEditable(True)
        for label, _ in STUDY_CATS:
            self.cat_input.addItem(label)
        if log and log.category:
            if self.cat_input.findText(log.category) < 0:
                self.cat_input.addItem(log.category)
            self.cat_input.setCurrentText(log.category)
        form.addRow("دسته:", self.cat_input)

        if log and log.task_activity:
            linked = QLabel(f"🗺 متصل به تسک: {log.task_activity}")
            linked.setWordWrap(True)
            linked.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
            form.addRow("", linked)

        self.date_input = QLineEdit(
            jalali.format_jalali(log.date) if log and log.date
            else jalali.format_jalali(_dt.date.today()))
        self.date_input.setPlaceholderText("مثال: ۱۴۰۵/۰۸/۲۰ یا 2026-11-05")
        self.date_input.setToolTip("تاریخ شمسی (۱۴۰۵/۰۸/۲۰) یا میلادی (2026-11-05)")
        form.addRow("تاریخ:", self.date_input)
        self._date_hint = QLabel("")
        self._date_hint.setWordWrap(True)
        self._date_hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        form.addRow("", self._date_hint)
        self.date_input.textChanged.connect(self._update_date_hint)

        dur_row = QHBoxLayout()
        self.hours_spin = QSpinBox()
        self.hours_spin.setRange(0, 24)
        self.hours_spin.setSuffix(" ساعت")
        self.minutes_spin = QSpinBox()
        self.minutes_spin.setRange(0, 59)
        self.minutes_spin.setSuffix(" دقیقه")
        if log:
            self.hours_spin.setValue(min(24, log.minutes // 60))
            self.minutes_spin.setValue(log.minutes % 60)
        else:
            self.minutes_spin.setValue(45)
        dur_row.addWidget(self.hours_spin)
        dur_row.addWidget(self.minutes_spin)
        dur_row.addStretch()
        form.addRow("چقدر:", dur_row)

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("نکته‌های مهم، صفحه‌ها، وضعیت ذهنی… (اختیاری)")
        self.notes_input.setMaximumHeight(60)
        if log:
            self.notes_input.setPlainText(log.notes)
        form.addRow("یادداشت:", self.notes_input)

        form.addRow(dialog_buttons(self, "ذخیره", "انصراف"))
        self._update_date_hint()

    def _update_date_hint(self):
        raw = self.date_input.text().strip()
        if not raw:
            self._date_hint.setText("خالی = امروز")
            self._date_hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
            return
        date = jalali.parse_deadline(raw)
        if not date:
            self._date_hint.setText("✗ تاریخ نامعتبر است")
            self._date_hint.setStyleSheet(f"color:{theme.RED}; font-size:11px;")
            return
        if date > _dt.date.today():
            self._date_hint.setText("✗ تاریخ نمی‌تواند در آینده باشد")
            self._date_hint.setStyleSheet(f"color:{theme.RED}; font-size:11px;")
            return
        self._date_hint.setText(f"✓ {jalali.format_jalali(date, with_weekday=True)}")
        self._date_hint.setStyleSheet(f"color:{theme.GREEN}; font-size:11px;")

    def accept(self):
        topic = self.topic_input.text().strip()
        minutes = self.hours_spin.value() * 60 + self.minutes_spin.value()
        if not topic and not (self._log and self._log.task_activity):
            QMessageBox.warning(self, "خطا", "بگو چی خوندی — موضوع نمی‌تونه خالی باشه.")
            self.topic_input.setFocus()
            return
        if minutes <= 0:
            QMessageBox.warning(self, "خطا", "مدت مطالعه باید بیشتر از صفر دقیقه باشه.")
            return
        raw_date = self.date_input.text().strip()
        if raw_date:
            date = jalali.parse_deadline(raw_date)
            if date is None:
                QMessageBox.warning(
                    self, "تاریخ نامعتبر",
                    "تاریخ واردشده معتبر نیست.\nمثال: ۱۴۰۵/۰۸/۲۰ یا 2026-11-05")
                self.date_input.setFocus()
                return
        else:
            date = _dt.date.today()
        if date > _dt.date.today():
            QMessageBox.warning(self, "خطا", "تاریخ مطالعه نمی‌تونه آینده باشه.")
            self.date_input.setFocus()
            return
        old = self._log
        self.result = models.StudyLog(
            id=old.id if old else models._uid(),
            date=date,
            minutes=minutes,
            topic=topic,
            category=self.cat_input.currentText().strip(),
            roadmap_id=old.roadmap_id if old else "",
            task_activity=old.task_activity if old else "",
            source=old.source if old else "manual",
            notes=self.notes_input.toPlainText().strip(),
        )
        super().accept()


class StudyPage(QWidget):
    """صفحه مطالعه — ثبت دستی چی خوانده‌شده و مدت آن."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(12)

        header = SectionHeader("📖 مطالعه",
                               "ثبت چی خوندی و چقدر — تاریخچه کامل و آمار پیشرفت")
        self.btn_add = header.add_button("➕ ثبت مطالعه")
        self.btn_add.clicked.connect(self.add_log)
        outer.addWidget(header)

        # ردیف KPI
        kpis = QHBoxLayout()
        kpis.setSpacing(14)
        self.kpi_today = KpiCard("مطالعه امروز", "⏱", theme.ORANGE)
        self.kpi_week = KpiCard("۷ روز اخیر", "📅", theme.BLUE)
        self.kpi_total = KpiCard("جمع کل", "📈", theme.ACCENT_2)
        self.kpi_days = KpiCard("روزهای فعال", "🔥", theme.GREEN)
        for k in (self.kpi_today, self.kpi_week, self.kpi_total, self.kpi_days):
            kpis.addWidget(k)
        outer.addLayout(kpis)

        body = QHBoxLayout()
        body.setSpacing(14)

        # فرم ثبت سریع
        form_card, form_lay = make_card()
        form_lay.addWidget(QLabel("⚡ ثبت سریع همین حالا"))
        self.quick_topic = QLineEdit()
        self.quick_topic.setPlaceholderText("چی خوندی؟ (مثال: گرامر آلمانی — Perfekt)")
        self.quick_topic.returnPressed.connect(self.quick_add)
        form_lay.addWidget(self.quick_topic)
        self.quick_cat = QComboBox()
        for label, _ in STUDY_CATS:
            self.quick_cat.addItem(label)
        form_lay.addWidget(self.quick_cat)
        dur_row = QHBoxLayout()
        self.quick_hours = QSpinBox()
        self.quick_hours.setRange(0, 24)
        self.quick_hours.setSuffix(" ساعت")
        self.quick_minutes = QSpinBox()
        self.quick_minutes.setRange(0, 59)
        self.quick_minutes.setSuffix(" دقیقه")
        self.quick_minutes.setValue(30)
        dur_row.addWidget(self.quick_hours)
        dur_row.addWidget(self.quick_minutes)
        form_lay.addLayout(dur_row)
        btn_quick = QPushButton("✅ ثبت کن")
        btn_quick.setObjectName("primary")
        btn_quick.clicked.connect(self.quick_add)
        form_lay.addWidget(btn_quick)
        form_lay.addStretch()

        hint = QLabel(f"<span style='color:{theme.TEXT_DIM}; font-size:11px'>"
                      "💡 پومودورو هم وقتی تموم بشه خودکار اینجا ثبت می‌شه.<br>"
                      "برای تاریخ‌های دیگه از «➕ ثبت مطالعه» استفاده کن.</span>")
        hint.setTextFormat(Qt.TextFormat.RichText)
        hint.setWordWrap(True)
        form_lay.addWidget(hint)
        body.addWidget(form_card, 2)

        # تاریخچه
        hist_card, hist_lay = make_card()
        hist_lay.addWidget(QLabel("🕘 تاریخچه مطالعه"))
        self.hist_list = AutoHeightList()
        self.hist_list.setSpacing(4)
        self.hist_list.setWordWrap(True)
        hist_lay.addWidget(self.hist_list, 1)
        body.addWidget(hist_card, 3)

        outer.addLayout(body, 1)

    # ------------------------------------------------------------ رفرش

    def refresh(self):
        stats = self.store.study_stats()
        self.kpi_today.set_value(_fmt_compact(stats["today"]))
        self.kpi_today.setToolTip(
            f"{_fmt_minutes(stats['today'])} — امروز {_fa(jalali.format_jalali(_dt.date.today()))}")
        self.kpi_week.set_value(_fmt_compact(stats["week"]))
        self.kpi_week.setToolTip(f"{_fmt_minutes(stats['week'])} در ۷ روز اخیر")
        self.kpi_total.set_value(_fmt_compact(stats["total"]))
        self.kpi_total.setToolTip(
            f"{_fmt_minutes(stats['total'])} در {_fa(stats['sessions'])} جلسه")
        self.kpi_days.set_value(f"{_fa(stats['active_days'])} روز")
        self.kpi_days.setToolTip(
            f"{_fa(stats['active_days'])} روز فعال • {_fa(stats['sessions'])} جلسه")

        self.refresh_history()

    @staticmethod
    def _fmt(minutes: int) -> str:
        return _fmt_minutes(minutes)

    def refresh_history(self):
        self.hist_list.clear()
        # پایدار و نزولی: جدیدترین روز اول، و در یک روز جدیدترین جلسه اول
        logs = [s for _, s in sorted(
            enumerate(self.store.study_logs),
            key=lambda pair: (pair[1].date, pair[0]),
            reverse=True)]
        if not logs:
            item = QListWidgetItem("هنوز جلسه‌ای ثبت نشده — اولین مطالعته رو ثبت کن! 📖")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setSizeHint(QSize(0, 70))
            self.hist_list.addItem(item)
            return
        current_day = None
        for s in logs[:100]:
            if s.date != current_day:
                current_day = s.date
                day_item = QListWidgetItem(
                    f"📅 {jalali.format_jalali(s.date, with_weekday=True)}"
                    f"  —  {_fmt_minutes(self.store.study_minutes_on(s.date))}")
                day_item.setForeground(QColor(theme.ACCENT_2))
                font = day_item.font()
                font.setBold(True)
                day_item.setFont(font)
                day_item.setSizeHint(QSize(0, 34))
                self.hist_list.addItem(day_item)
            item = QListWidgetItem()
            widget = self._row(s)
            self.hist_list.add_widget_row(item, widget)

    def _row(self, s: models.StudyLog) -> QFrame:
        widget = QFrame()
        widget.setObjectName("card")
        lay = QHBoxLayout(widget)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(10)

        color = STUDY_CAT_COLORS.get(s.category, theme.TEXT_DIM)
        icon = "🍅" if s.source == "pomodoro" else "✍️"
        raw_title = s.topic or s.task_activity or "بدون موضوع"

        col = QVBoxLayout()
        col.setSpacing(2)
        title_bits = (f"<span style='color:{color}; font-size:14px'>{icon}</span> "
                      f"<b>{html.escape(raw_title)}</b>")
        if s.category:
            title_bits += (f"  <span style='color:{theme.TEXT_DIM}; font-size:11px'>"
                           f"— {html.escape(s.category)}</span>")
        title = QLabel(title_bits)
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setWordWrap(True)
        col.addWidget(title)

        meta_bits = [f"<span style='color:{theme.ORANGE}; font-weight:700'>"
                     f"⏱ {_fmt_minutes(s.minutes)}</span>"]
        if s.source == "pomodoro":
            meta_bits.append(f"<span style='color:{theme.TEXT_DIM}'>🍅 پومودورو</span>")
        if s.topic and s.task_activity:
            meta_bits.append(
                f"<span style='color:{theme.TEXT_DIM}; font-size:11px'>"
                f"🗺 {html.escape(s.task_activity[:60])}</span>")
        meta = QLabel("  •  ".join(meta_bits))
        meta.setTextFormat(Qt.TextFormat.RichText)
        meta.setWordWrap(True)
        col.addWidget(meta)
        if s.notes:
            notes = QLabel(f"📝 {s.notes[:180]}")
            notes.setTextFormat(Qt.TextFormat.PlainText)
            notes.setWordWrap(True)
            notes.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
            col.addWidget(notes)
        lay.addLayout(col, 1)

        edit_btn = QPushButton("✏️")
        edit_btn.setObjectName("iconBtn")
        edit_btn.setFixedWidth(36)
        edit_btn.setToolTip("ویرایش جلسه")
        edit_btn.clicked.connect(lambda _, log=s: self.edit_log(log))
        del_btn = QPushButton("🗑")
        del_btn.setObjectName("iconBtnDanger")
        del_btn.setFixedWidth(36)
        del_btn.setToolTip("حذف جلسه")
        del_btn.clicked.connect(lambda _, log=s: self.delete_log(log))
        lay.addWidget(edit_btn, 0, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(del_btn, 0, Qt.AlignmentFlag.AlignTop)
        return widget

    # ------------------------------------------------------------ اکشن‌ها

    def add_log(self):
        dlg = StudyLogDialog(self)
        if dlg.exec() and dlg.result:
            self.store.study_logs.append(dlg.result)
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message(
                f"ثبت شد — {_fmt_minutes(dlg.result.minutes)} مطالعه 📖")

    def quick_add(self):
        topic = self.quick_topic.text().strip()
        minutes = self.quick_hours.value() * 60 + self.quick_minutes.value()
        if not topic:
            self.window.toast.show_message("بگو چی خوندی اول 📝", success=False)
            self.quick_topic.setFocus()
            return
        if minutes <= 0:
            self.window.toast.show_message("مدت باید بیشتر از صفر باشه ⏱", success=False)
            return
        self.store.add_study_log(
            minutes=minutes, topic=topic,
            category=self.quick_cat.currentText(), source="manual")
        self.store.save()
        self.quick_topic.clear()
        self.refresh()
        self.window.refresh_dashboard()
        self.window.toast.show_message(f"ثبت شد — {_fmt_minutes(minutes)} مطالعه 📖")

    def edit_log(self, log: models.StudyLog):
        dlg = StudyLogDialog(self, log=log)
        if dlg.exec() and dlg.result:
            try:
                idx = self.store.study_logs.index(log)
            except ValueError:
                self.refresh()
                return
            dlg.result.id = log.id
            dlg.result.source = log.source
            dlg.result.roadmap_id = log.roadmap_id
            dlg.result.task_activity = log.task_activity
            self.store.study_logs[idx] = dlg.result
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("جلسه مطالعه ویرایش شد ✏️")

    def delete_log(self, log: models.StudyLog):
        name = log.topic or log.task_activity or "بدون موضوع"
        if QMessageBox.question(self, "حذف جلسه",
                                f"«{name}» حذف شود؟") == \
                QMessageBox.StandardButton.Yes:
            try:
                self.store.study_logs.remove(log)
            except ValueError:
                self.refresh()
                return
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("جلسه مطالعه حذف شد", success=False)
