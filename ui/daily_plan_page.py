"""صفحه پلنر روزانه — تقویم ماهانه شمسی + پلنر روزانه با تایم‌لاین."""
from __future__ import annotations

import datetime as _dt
import html

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidgetItem, QMessageBox,
    QPushButton, QSizePolicy, QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)

from ..core import models, jalali
from . import theme
from .widgets import AutoHeightList, SectionHeader, dialog_buttons, make_card

CATS = [
    ("📚 درس", "#4f8cff"),
    ("💻 پروژه", "#7c5cff"),
    ("🗣 زبان", "#00d4aa"),
    ("🏋️ ورزش", "#2ecc71"),
    ("💼 کار", "#f59e0b"),
    ("📌 دیگر", "#8b91a8"),
]
CAT_COLORS = dict(CATS)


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


class DayCell(QFrame):
    """خانه تقویم ماهانه با نقطه‌های فعالیت."""

    def __init__(self, page, day: _dt.date | None):
        super().__init__()
        self.setObjectName("dayCell")
        self.page = page
        self.day = day
        self.setMinimumSize(46, 58)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(5, 3, 5, 3)
        lay.setSpacing(1)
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
        self.info_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:9px;")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(top)
        lay.addWidget(self.info_label)
        lay.addStretch()

    def _style(self, selected: bool = False):
        if self.day is None:
            # انتخابگر محدود به خود سلول؛ وگرنه استایل به لیبل‌های فرزند (که QFrame‌اند) هم اعمال می‌شود
            self.setStyleSheet("QFrame#dayCell { background: transparent; border: none; }")
            return
        is_today = self.day == _dt.date.today()
        if selected:
            border, bg = f"2px solid {theme.ACCENT}", theme.BG_SELECTED
        elif is_today:
            border, bg = f"2px solid {theme.ACCENT_2}", theme.BG_TODAY
        else:
            border, bg = f"1px solid {theme.BORDER}", theme.BG_CARD
        self.setStyleSheet(
            f"QFrame#dayCell {{ background: {bg}; border: {border}; border-radius: 10px; }}")

    def update_content(self, activities: list, current_jy: int, current_jm: int):
        if self.day is None:
            self.setVisible(False)
            return
        self.setVisible(True)
        jy, jm, jd = jalali.date_to_jalali(self.day)
        other = (jy, jm) != (current_jy, current_jm)
        fg = theme.TEXT_DIM if other else theme.TEXT
        weight = "600" if other else "800"
        self.num_label.setText(
            f"<span style='color:{fg}; font-size:12px; font-weight:{weight}'>"
            f"{jalali.to_persian_digits(jd)}</span>")
        self.num_label.setTextFormat(Qt.TextFormat.RichText)

        dots = ""
        seen = set()
        for a in activities[:4]:
            color = CAT_COLORS.get(a.category, theme.TEXT_DIM)
            if color in seen:
                continue
            seen.add(color)
            dots += f"<span style='color:{color}; font-size:9px'>●</span>"
        self.dots_label.setText(dots)
        self.dots_label.setTextFormat(Qt.TextFormat.RichText)

        if activities:
            done = sum(1 for a in activities if a.done)
            mins = sum(a.duration_min for a in activities)
            text = jalali.to_persian_digits(f"{done}/{len(activities)}")
            if mins >= 60:
                text += " • " + jalali.to_persian_digits(f"{mins // 60}") + "س"
            self.info_label.setText(text)
            self.info_label.setToolTip(f"{len(activities)} فعالیت — {mins} دقیقه")
        else:
            self.info_label.setText("")
            self.info_label.setToolTip("")
        self._style(selected=(self.day == self.page.selected_day))

    def mousePressEvent(self, event):
        if self.day:
            self.page.select_day(self.day)
        super().mousePressEvent(event)


class DailyPlanPage(QWidget):
    """پلنر روزانه — تقویم شمسی + فعالیت‌های روز."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        today = _dt.date.today()
        # ناوبری ماه بر اساس تقویم جلالی
        self.view_jy, self.view_jm, _ = jalali.date_to_jalali(today)
        self.selected_day: _dt.date = today
        self.cells: list[DayCell] = []
        self._build()

    # ------------------------------------------------------------ UI

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(12)

        self.header = SectionHeader("📅 پلنر روزانه",
                                    "تقویم شمسی + زمان‌بندی روزانه با اتصال به رودمپ")
        self.btn_add = self.header.add_button("➕ فعالیت جدید")
        self.btn_add.clicked.connect(self.add_activity)
        outer.addWidget(self.header)

        body = QHBoxLayout()
        body.setSpacing(14)

        # ---------------- ستون راست: تقویم ماهانه (چیدمان بومی راست‌به‌چپ:
        # شنبه ستون اول از راست ... جمعه ستون آخر از چپ)
        cal_card, cal_lay = make_card()
        nav = QHBoxLayout()
        self.month_label = QLabel()
        self.month_label.setObjectName("h2")
        self.month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # ناوبری تقویم شمسی (RTL): «ماه قبل» سمت راست و رو به راست، «ماه بعد» سمت چپ و رو به چپ.
        # از مثلث‌های ▶/◀ استفاده می‌شود چون کاراکترهای ❯/❮ توسط QPushButton در RTL آینه می‌شوند.
        btn_prev = QPushButton("▶")
        btn_prev.setObjectName("iconBtn")
        btn_prev.setFixedWidth(44)
        btn_prev.setToolTip("ماه قبل")
        btn_prev.setAccessibleName("ماه قبل")
        btn_prev.clicked.connect(lambda: self.change_month(-1))
        btn_next = QPushButton("◀")
        btn_next.setObjectName("iconBtn")
        btn_next.setFixedWidth(44)
        btn_next.setToolTip("ماه بعد")
        btn_next.setAccessibleName("ماه بعد")
        btn_next.clicked.connect(lambda: self.change_month(1))
        btn_today = QPushButton("امروز")
        btn_today.clicked.connect(self.go_today)
        nav.addWidget(btn_prev)
        nav.addWidget(self.month_label, 1)
        nav.addWidget(btn_next)
        nav.addWidget(btn_today)
        cal_lay.addLayout(nav)

        # ردیف روزهای هفته (شنبه‌محور، هم‌جهت با ستون‌های گرید)
        weekdays = QHBoxLayout()
        weekdays.setSpacing(4)
        for name in ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]:
            lbl = QLabel(name)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px; font-weight:700;")
            lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            lbl.setMinimumWidth(0)
            weekdays.addWidget(lbl)
        cal_lay.addLayout(weekdays)

        self.grid_holder = QGridLayout()
        self.grid_holder.setSpacing(4)
        for c in range(7):
            self.grid_holder.setColumnStretch(c, 1)
        cal_lay.addLayout(self.grid_holder)

        # راهنمای رنگ‌ها
        legend = QHBoxLayout()
        legend.setSpacing(8)
        for label, color in CATS:
            dot = QLabel(f"<span style='color:{color}'>●</span> {html.escape(label)}")
            dot.setTextFormat(Qt.TextFormat.RichText)
            dot.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:10px;")
            legend.addWidget(dot)
        legend.addStretch()
        cal_lay.addLayout(legend)

        body.addWidget(cal_card, 3)

        # ---------------- ستون چپ: پلنر روز
        day_card, day_lay = make_card()
        day_card.setMinimumWidth(340)
        self.day_title = QLabel()
        self.day_title.setObjectName("h2")
        self.day_title.setWordWrap(True)
        day_lay.addWidget(self.day_title)

        self.day_stats = QLabel()
        self.day_stats.setObjectName("dim")
        self.day_stats.setWordWrap(True)
        day_lay.addWidget(self.day_stats)

        self.day_list = AutoHeightList()
        self.day_list.setSpacing(4)
        day_lay.addWidget(self.day_list, 1)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(6)
        btn_add_day = QPushButton("➕ فعالیت برای این روز")
        btn_add_day.setObjectName("primary")
        btn_add_day.clicked.connect(self.add_activity)
        btn_copy_prev = QPushButton("📋 کپی از دیروز")
        btn_copy_prev.clicked.connect(self.copy_from_previous_day)
        quick_row.addWidget(btn_add_day, 1)
        quick_row.addWidget(btn_copy_prev)
        day_lay.addLayout(quick_row)

        body.addWidget(day_card, 2)
        outer.addLayout(body, 1)

        self._init_grid()

    def _init_grid(self):
        """ساخت ۴۲ خانه تقویم (۶ هفته)."""
        self.cells = []
        for i in range(42):
            cell = DayCell(self, None)
            self.cells.append(cell)
            self.grid_holder.addWidget(cell, i // 7, i % 7)
        for r in range(6):
            self.grid_holder.setRowStretch(r, 1)

    # ------------------------------------------------------------ ناوبری ماه

    def change_month(self, delta: int):
        jm = self.view_jm + delta
        jy = self.view_jy
        if jm > 12:
            jm = 1
            jy += 1
        elif jm < 1:
            jm = 12
            jy -= 1
        self.view_jy, self.view_jm = jy, jm
        # روز انتخاب‌شده هم به ماه جدید منتقل شود تا «افزودن فعالیت» به ماه دیدنی اضافه کند
        sel_jy, sel_jm, _ = jalali.date_to_jalali(self.selected_day)
        if (sel_jy, sel_jm) != (jy, jm):
            self.selected_day = jalali.jalali_to_date(jy, jm, 1)
        self.refresh()

    def go_today(self):
        today = _dt.date.today()
        self.view_jy, self.view_jm, _ = jalali.date_to_jalali(today)
        self.selected_day = today
        self.refresh()

    def select_day(self, day: _dt.date):
        self.selected_day = day
        jy, jm, _ = jalali.date_to_jalali(day)
        if (jy, jm) != (self.view_jy, self.view_jm):
            self.view_jy, self.view_jm = jy, jm
        self.refresh()

    # ------------------------------------------------------------ رفرش

    def refresh(self):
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
            f"⏱ {total_text} برنامه‌ریزی‌شده  •  "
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
            item.setSizeHint(QSize(0, 64))
            self.day_list.addItem(item)

    def _activity_row(self, a: models.PlannedActivity) -> QFrame:
        widget = QFrame()
        widget.setObjectName("card")
        lay = QHBoxLayout(widget)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(6)

        color = CAT_COLORS.get(a.category, theme.TEXT_DIM)

        col = QVBoxLayout()
        col.setSpacing(2)
        title_text = html.escape(a.title)
        if a.done:
            title_bits = (f"<span style='color:{color}; font-size:15px'>●</span> "
                          f"<s style='color:{theme.TEXT_DIM}'><b>{title_text}</b></s>")
        else:
            title_bits = (f"<span style='color:{color}; font-size:15px'>●</span> "
                          f"<b>{title_text}</b>")
        if a.category:
            title_bits += (f"  <span style='color:{theme.TEXT_DIM}; font-size:11px'>"
                           f"— {html.escape(a.category)}</span>")
        title = QLabel(title_bits)
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setWordWrap(True)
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
        meta.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 11px;")
        meta.setWordWrap(True)
        col.addWidget(title)
        col.addWidget(meta)

        lay.addLayout(col, 1)

        done_btn = QPushButton("✅" if a.done else "⬜")
        done_btn.setObjectName("iconBtn")
        done_btn.setFixedWidth(36)
        done_btn.setToolTip("تغییر وضعیت انجام")
        done_btn.clicked.connect(lambda _, act=a: self.toggle_done(act))
        edit_btn = QPushButton("✏️")
        edit_btn.setObjectName("iconBtn")
        edit_btn.setFixedWidth(36)
        edit_btn.setToolTip("ویرایش فعالیت")
        edit_btn.clicked.connect(lambda _, act=a: self.edit_activity(act))
        del_btn = QPushButton("🗑")
        del_btn.setObjectName("iconBtnDanger")
        del_btn.setFixedWidth(36)
        del_btn.setToolTip("حذف فعالیت")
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
