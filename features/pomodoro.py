"""تایمر پومودورو — شمارش معکوس کار/استراحت با ثبت خودکار مطالعه."""
from __future__ import annotations

import datetime as _dt

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget, QFrame,
)

from ..core import jalali
from ..ui import theme

WORK = "work"
BREAK = "break"
MIN_WORK = 1
MAX_WORK = 180


class PomodoroWidget(QFrame):
    """پنل پومودورو در نوار کنار — به استور ساعتمطالعه اضافه می‌کند."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        self.setObjectName("card")
        self.mode = WORK
        self.remaining = self._work_minutes() * 60
        self.total = self.remaining

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        title_row = QHBoxLayout()
        self.title = QLabel("⏱ پومودورو")
        self.title.setObjectName("h2")
        title_row.addWidget(self.title)
        title_row.addStretch()
        self.mode_label = QLabel("کار")
        self.mode_label.setStyleSheet(f"color: {theme.ACCENT_2}; font-weight: 700;")
        title_row.addWidget(self.mode_label)
        lay.addLayout(title_row)

        # انتخاب تمرکز — متن بلند نباید عرض سایدبار را باز کند (فقط داخل خود کامبو کوتاه می‌شود)
        self.focus_combo = QComboBox()
        self.focus_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.focus_combo.setMinimumContentsLength(6)
        self.focus_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.focus_combo.setMinimumWidth(0)
        self.focus_combo.addItem("— بدون تمرکز —", "")
        self._reload_focus()
        lay.addWidget(self.focus_combo)

        self.time_label = QLabel()
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setStyleSheet(
            f"font-size: 34px; font-weight: 800; color: {theme.TEXT};")
        lay.addWidget(self.time_label)

        self.ring_bar = QLabel("")
        self.ring_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ring_bar.setWordWrap(True)
        self.ring_bar.setStyleSheet(
            f"color: {theme.TEXT_DIM}; font-size: 11px;")
        lay.addWidget(self.ring_bar)

        btn_row = QHBoxLayout()
        self.start_btn = QPushButton("▶ شروع")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self.toggle)
        self.reset_btn = QPushButton("↺")
        self.reset_btn.setObjectName("iconBtn")
        self.reset_btn.setToolTip("بازنشانی تایمر")
        self.reset_btn.setFixedWidth(44)
        self.reset_btn.clicked.connect(self.reset)
        btn_row.addWidget(self.start_btn, 1)
        btn_row.addWidget(self.reset_btn)
        lay.addLayout(btn_row)

        self.today_label = QLabel()
        self.today_label.setObjectName("dim")
        self.today_label.setWordWrap(True)
        lay.addWidget(self.today_label)

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)
        self._update_labels()

    # ------------------------------------------------------------ helpers

    def _work_minutes(self) -> int:
        try:
            value = int(self.store.settings.get("pomodoro_work", 25))
        except (TypeError, ValueError):
            value = 25
        return max(MIN_WORK, min(MAX_WORK, value))

    def _break_minutes(self) -> int:
        try:
            value = int(self.store.settings.get("pomodoro_break", 5))
        except (TypeError, ValueError):
            value = 5
        return max(1, min(60, value))

    def _reload_focus(self):
        current = self.focus_combo.currentData()
        self.focus_combo.blockSignals(True)
        self.focus_combo.clear()
        self.focus_combo.addItem("— بدون تمرکز —", "")
        rm = self.store.active_roadmap()
        if rm:
            for t in rm.all_tasks():
                if not t.is_done:
                    self.focus_combo.addItem(f"{t.activity[:28]}", t.activity)
        if current:
            idx = self.focus_combo.findData(current)
            if idx >= 0:
                self.focus_combo.setCurrentIndex(idx)
        self.focus_combo.blockSignals(False)
        self.focus_combo.setToolTip(self.focus_combo.currentText())

    def reload_focus(self):
        self._reload_focus()
        self.refresh_today()

    def refresh_today(self):
        """به‌روزرسانی آمار امروز (بعد از ثبت مطالعه یا تغییر هدف روزانه)."""
        self._update_labels()

    def refresh_theme(self):
        """اعمال رنگ‌های تم فعال روی استایل‌های درون‌خطی پومودورو."""
        self.time_label.setStyleSheet(
            f"font-size: 34px; font-weight: 800; color: {theme.TEXT};")
        self.ring_bar.setStyleSheet(
            f"color: {theme.TEXT_DIM}; font-size: 11px;")
        color = theme.GREEN if self.mode == BREAK else theme.ACCENT_2
        self.mode_label.setStyleSheet(f"color: {color}; font-weight: 700;")

    def apply_settings(self):
        """اعمال تنظیمات جدید پومودورو (از صفحه تنظیمات)."""
        if not self.timer.isActive() and self.remaining == self.total:
            # تایمر در حالت آماده است: مدت‌های جدید را نشان بده
            if self.mode == WORK:
                self.remaining = self._work_minutes() * 60
            else:
                self.remaining = self._break_minutes() * 60
            self.total = self.remaining
            self.start_btn.setText("▶ شروع")
        self._update_labels()

    def flush_on_close(self):
        """ذخیره زمان سپری‌شده جلسهٔ در حال اجرا هنگام بستن برنامه."""
        if self.mode != WORK or not self.timer.isActive():
            return
        elapsed = max(0, self.total - self.remaining)
        minutes = elapsed // 60
        if minutes <= 0:
            return
        activity = self.focus_combo.currentData() or ""
        self.store.add_study_log(
            minutes=minutes, task_activity=activity, topic=activity,
            source="pomodoro", notes="جلسهٔ نیمه‌کاره هنگام بستن برنامه")
        self.timer.stop()
        # تا در صورت ذخیرهٔ دوباره (closeEvent) دوباره ثبت نشود
        self.mode = WORK
        self.remaining = self._work_minutes() * 60
        self.total = self.remaining

    # ------------------------------------------------------------ منطق تایمر

    def toggle(self):
        if self.timer.isActive():
            self.timer.stop()
            self.start_btn.setText("▶ ادامه")
        else:
            self.timer.start()
            self.start_btn.setText("⏸ توقف")

    def reset(self):
        self.timer.stop()
        self.mode = WORK
        self.remaining = self._work_minutes() * 60
        self.total = self.remaining
        self.start_btn.setText("▶ شروع")
        self.mode_label.setText("کار")
        self.mode_label.setStyleSheet(f"color: {theme.ACCENT_2}; font-weight: 700;")
        self._update_labels()

    def tick(self):
        self.remaining -= 1
        if self.remaining <= 0:
            self.timer.stop()
            self._session_finished()
        self._update_labels()

    def _session_finished(self):
        if self.mode == WORK:
            minutes = max(1, int(round(self.total / 60)))
            activity = self.focus_combo.currentData() or ""
            self.store.add_study_log(minutes=minutes, task_activity=activity,
                                     topic=activity, source="pomodoro")
            self.store.save()
            self.window.refresh_dashboard()
            if hasattr(self.window, "study_page"):
                self.window.study_page.refresh()
            self.window.toast.show_message(
                f"🍅 {jalali.to_persian_digits(minutes)} دقیقه کار تمام شد — "
                f"{jalali.to_persian_digits(minutes)} دقیقه مطالعه ثبت شد. وقت استراحت است!")
            self.mode = BREAK
            self.remaining = self._break_minutes() * 60
            self.total = self.remaining
            self.mode_label.setText("استراحت")
            self.mode_label.setStyleSheet(f"color: {theme.GREEN}; font-weight: 700;")
        else:
            self.window.toast.show_message("☕ استراحت تمام شد — بریم سراغ پومودورو بعدی!")
            self.mode = WORK
            self.remaining = self._work_minutes() * 60
            self.total = self.remaining
            self.mode_label.setText("کار")
            self.mode_label.setStyleSheet(f"color: {theme.ACCENT_2}; font-weight: 700;")
        self.start_btn.setText("▶ شروع")

    def _update_labels(self):
        m, s = divmod(max(0, self.remaining), 60)
        self.time_label.setText(jalali.to_persian_digits(f"{m:02d}:{s:02d}"))
        today_minutes = self.store.study_minutes_on(_dt.date.today())
        try:
            goal = int(self.store.settings.get("daily_goal_minutes", 120))
        except (TypeError, ValueError):
            goal = 120
        pct = min(100, int(today_minutes / goal * 100)) if goal > 0 else 0
        hours, rem = divmod(today_minutes, 60)
        self.today_label.setText(jalali.to_persian_digits(
            f"امروز: {hours}:{rem:02d} ساعت از هدف {goal} دقیقه ({pct}٪)"))
