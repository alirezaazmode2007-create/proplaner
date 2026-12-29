"""صفحه اهداف — هدف‌گذاری، ماموریت‌های روزانه/هفتگی/ماهانه و دستاوردها."""
from __future__ import annotations

import datetime as _dt
import html

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidgetItem, QMessageBox, QProgressBar, QPushButton, QScrollArea,
    QSlider, QTabWidget, QTextEdit, QVBoxLayout, QWidget, QFrame,
)

from ..core import models, jalali
from . import theme
from .widgets import AutoHeightList, SectionHeader, dialog_buttons, make_card


def _fa(text) -> str:
    return jalali.to_persian_digits(str(text))


class GoalDialog(QDialog):
    def __init__(self, parent, roadmaps: list[models.Roadmap], goal: models.Goal | None = None):
        super().__init__(parent)
        self._goal = goal
        self.setWindowTitle("ویرایش هدف" if goal else "هدف جدید")
        self.setMinimumWidth(420)
        self.result_goal: models.Goal | None = None

        form = QFormLayout(self)
        self.title_input = QLineEdit(goal.title if goal else "")
        self.title_input.setPlaceholderText("مثال: قبولی TU Berlin")
        form.addRow("عنوان هدف:", self.title_input)

        self.date_input = QLineEdit()
        self.date_input.setPlaceholderText("مثال: ۱۴۰۵/۱۲/۲۹ (اختیاری)")
        self.date_input.setToolTip("تاریخ شمسی (۱۴۰۵/۱۲/۲۹) یا میلادی (2027-03-20)")
        if goal and goal.target_date:
            self.date_input.setText(jalali.format_jalali(goal.target_date))
        form.addRow("تاریخ هدف:", self.date_input)

        self.category_input = QLineEdit(goal.category if goal else "")
        self.category_input.setPlaceholderText("مثال: تحصیلی / شغلی / زبان")
        form.addRow("دسته:", self.category_input)

        self.rm_combo = QComboBox()
        self.rm_combo.addItem("— بدون اتصال —", "")
        for rm in roadmaps:
            self.rm_combo.addItem(f"{rm.icon} {rm.name}", rm.id)
        if goal and goal.roadmap_id:
            idx = self.rm_combo.findData(goal.roadmap_id)
            if idx >= 0:
                self.rm_combo.setCurrentIndex(idx)
        form.addRow("اتصال به رودمپ:", self.rm_combo)

        self.progress_input = QSlider(Qt.Orientation.Horizontal)
        self.progress_input.setRange(0, 100)
        self.progress_input.setValue(goal.progress_pct if goal else 0)
        self.progress_value = QLabel(_fa(f"{self.progress_input.value()}٪"))
        self.progress_value.setMinimumWidth(42)
        self.progress_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_input.valueChanged.connect(
            lambda v: self.progress_value.setText(_fa(f"{v}٪")))
        prow = QHBoxLayout()
        prow.addWidget(self.progress_input)
        prow.addWidget(self.progress_value)
        form.addRow("پیشرفت:", prow)

        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(70)
        if goal:
            self.notes_input.setPlainText(goal.notes)
        form.addRow("یادداشت:", self.notes_input)

        form.addRow(dialog_buttons(self, "ذخیره", "انصراف"))

    def accept(self):
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "خطا", "عنوان هدف خالی است.")
            self.title_input.setFocus()
            return
        raw_date = self.date_input.text().strip()
        target = None
        if raw_date:
            target = jalali.parse_deadline(raw_date)
            if target is None:
                QMessageBox.warning(
                    self, "تاریخ نامعتبر",
                    "تاریخ هدف معتبر نیست.\nمثال: ۱۴۰۵/۱۲/۲۹ یا 2027-03-20")
                self.date_input.setFocus()
                return
        self.result_goal = models.Goal(
            id=self._goal.id if self._goal else models._uid(),
            title=title,
            target_date=target,
            category=self.category_input.text().strip(),
            roadmap_id=self.rm_combo.currentData() or "",
            progress_pct=self.progress_input.value(),
            notes=self.notes_input.toPlainText().strip(),
            done=self._goal.done if self._goal else False,
        )
        super().accept()


class AchievementDialog(QDialog):
    def __init__(self, parent, achievement: models.Achievement | None = None):
        super().__init__(parent)
        self._achievement = achievement
        self.setWindowTitle("ویرایش دستاورد" if achievement else "ثبت دستاورد")
        self.setMinimumWidth(400)
        self.result: models.Achievement | None = None

        form = QFormLayout(self)
        self.title_input = QLineEdit(achievement.title if achievement else "")
        self.title_input.setPlaceholderText("مثال: نمره ۲۰ در کارگاه کامپیوتر")
        form.addRow("دستاورد:", self.title_input)

        self.category_input = QComboBox()
        self.category_input.setEditable(True)
        self.category_input.addItems(["🎯 درسی", "💻 فنی", "🗣 زبان", "🏆 مسابقه", "📜 مدرک"])
        if achievement and achievement.category:
            self.category_input.setCurrentText(achievement.category)
        form.addRow("دسته:", self.category_input)

        self.date_input = QLineEdit()
        self.date_input.setPlaceholderText("مثال: ۱۴۰۵/۰۸/۲۰ (خالی = امروز)")
        self.date_input.setToolTip("تاریخ شمسی (۱۴۰۵/۰۸/۲۰) یا میلادی (2026-11-05)")
        if achievement and achievement.date:
            self.date_input.setText(jalali.format_jalali(achievement.date))
        else:
            self.date_input.setText(jalali.format_jalali(_dt.date.today()))
        form.addRow("تاریخ:", self.date_input)

        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(60)
        if achievement:
            self.notes_input.setPlainText(achievement.notes)
        form.addRow("توضیح:", self.notes_input)

        form.addRow(dialog_buttons(self, "ذخیره", "انصراف"))

    def accept(self):
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "خطا", "عنوان دستاورد خالی است.")
            self.title_input.setFocus()
            return
        raw_date = self.date_input.text().strip()
        date = jalali.parse_deadline(raw_date) if raw_date else None
        if raw_date and date is None:
            QMessageBox.warning(
                self, "تاریخ نامعتبر",
                "تاریخ واردشده معتبر نیست.\nمثال: ۱۴۰۵/۰۸/۲۰ یا 2026-11-05")
            self.date_input.setFocus()
            return
        self.result = models.Achievement(
            id=self._achievement.id if self._achievement else models._uid(),
            title=title,
            category=self.category_input.currentText().strip(),
            date=date,
            notes=self.notes_input.toPlainText().strip(),
        )
        super().accept()


class MissionRow(QWidget):
    """ردیف ماموریت با دکمه انجام و زنجیره."""

    def __init__(self, page, mission: models.Mission):
        super().__init__()
        self.page = page
        self.mission = mission
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(8)

        self.title_label = QLabel()
        self.title_label.setWordWrap(True)
        self.check_btn = QPushButton()
        self.check_btn.setMinimumWidth(110)
        self.check_btn.clicked.connect(self.toggle)
        delete_btn = QPushButton("🗑")
        delete_btn.setObjectName("iconBtnDanger")
        delete_btn.setFixedWidth(36)
        delete_btn.setToolTip("حذف ماموریت")
        delete_btn.clicked.connect(self.remove)

        lay.addWidget(self.title_label, 1)
        lay.addWidget(self.check_btn)
        lay.addWidget(delete_btn)
        self.update_ui()

    def update_ui(self):
        m = self.mission
        icon = {"روزانه": "📅", "هفتگی": "🗓", "ماهانه": "📆"}.get(m.repeat, "📅")
        title = html.escape(m.title)
        if m.done:
            body = f"<s style='color:{theme.TEXT_DIM}'>{title}</s>"
        else:
            body = f"<b>{title}</b>"
        streak = f"  🔥 {_fa(m.streak)}" if m.streak else ""
        period = {"روزانه": "روزانه", "هفتگی": "این هفته", "ماهانه": "این ماه"}.get(m.repeat, m.repeat)
        self.title_label.setText(f"{icon} {body}{streak}  "
                                 f"<span style='color:{theme.TEXT_DIM};font-size:10px'>({period})</span>")
        self.title_label.setTextFormat(Qt.TextFormat.RichText)
        self.title_label.setStyleSheet("")
        self.check_btn.setText("✅ انجام شد" if m.done else "انجام دادم")
        self.check_btn.setObjectName("success" if m.done else "")
        # تغییر objectName بدون polish مجدد روی استایل اعمال نمی‌شود
        self.check_btn.style().unpolish(self.check_btn)
        self.check_btn.style().polish(self.check_btn)

    def toggle(self):
        m = self.mission
        done = self.page.store.toggle_mission(m)
        self.page.store.save()
        self.page.refresh_missions()
        self.page.window.refresh_dashboard()
        if done:
            self.page.window.toast.show_message(
                f"🔥 زنجیره {_fa(m.streak)} تایی — آفرین!")

    def remove(self):
        try:
            self.page.store.missions.remove(self.mission)
        except ValueError:
            pass
        self.page.store.save()
        self.page.refresh_missions()
        self.page.window.refresh_dashboard()
        self.page.window.toast.show_message("ماموریت حذف شد", success=False)


class GoalsPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(12)

        header = SectionHeader("🎯 اهداف و ماموریت‌ها",
                               "هدف‌گذاری بلندمدت، ماموریت‌های تکرارشونده و دستاوردها")
        outer.addWidget(header)

        tabs = QTabWidget()

        # ---------------- تب اهداف
        goals_tab = QWidget()
        goals_lay = QVBoxLayout(goals_tab)
        btn_add_goal = QPushButton("➕ هدف جدید")
        btn_add_goal.setObjectName("primary")
        btn_add_goal.setFixedWidth(140)
        btn_add_goal.clicked.connect(self.add_goal)
        goals_lay.addWidget(btn_add_goal, alignment=Qt.AlignmentFlag.AlignRight)
        self.goals_list = AutoHeightList()
        self.goals_list.setSpacing(4)
        goals_lay.addWidget(self.goals_list)
        tabs.addTab(goals_tab, "🎯 هدف‌ها")

        # ---------------- تب ماموریت‌ها
        missions_tab = QWidget()
        missions_lay = QVBoxLayout(missions_tab)
        add_row = QHBoxLayout()
        self.mission_input = QLineEdit()
        self.mission_input.setPlaceholderText("ماموریت جدید… (مثال: ۳۰ دقیقه آلمانی)")
        self.mission_input.returnPressed.connect(self.add_mission)
        self.mission_repeat = QComboBox()
        self.mission_repeat.addItems([models.REPEAT_DAILY, models.REPEAT_WEEKLY, models.REPEAT_MONTHLY])
        btn_add_mission = QPushButton("➕ افزودن")
        btn_add_mission.setObjectName("primary")
        btn_add_mission.clicked.connect(self.add_mission)
        add_row.addWidget(self.mission_input, 1)
        add_row.addWidget(self.mission_repeat)
        add_row.addWidget(btn_add_mission)
        missions_lay.addLayout(add_row)

        mission_scroll = QScrollArea()
        mission_scroll.setWidgetResizable(True)
        mission_scroll.setFrameShape(QFrame.Shape.NoFrame)
        mission_holder = QWidget()
        self.missions_container = QVBoxLayout(mission_holder)
        self.missions_container.setContentsMargins(0, 4, 0, 0)
        self.missions_container.setSpacing(4)
        mission_scroll.setWidget(mission_holder)
        missions_lay.addWidget(mission_scroll, 1)
        tabs.addTab(missions_tab, "🔁 ماموریت‌ها")

        # ---------------- تب دستاوردها
        ach_tab = QWidget()
        ach_lay = QVBoxLayout(ach_tab)
        btn_add_ach = QPushButton("🏅 ثبت دستاورد")
        btn_add_ach.setObjectName("primary")
        btn_add_ach.setFixedWidth(140)
        btn_add_ach.clicked.connect(self.add_achievement)
        ach_lay.addWidget(btn_add_ach, alignment=Qt.AlignmentFlag.AlignRight)
        self.ach_list = AutoHeightList()
        self.ach_list.setSpacing(4)
        self.ach_list.setWordWrap(True)
        ach_lay.addWidget(self.ach_list)
        tabs.addTab(ach_tab, "🏅 دستاوردها")

        outer.addWidget(tabs, 1)

    # ------------------------------------------------------------ رفرش

    def refresh(self):
        if self.store.sync_missions():
            self.store.save()
        self.refresh_goals()
        self.refresh_missions()
        self.refresh_achievements()

    def refresh_goals(self):
        self.goals_list.clear()
        for g in self.store.goals:
            item = QListWidgetItem()
            widget = QFrame()
            widget.setObjectName("card")
            lay = QHBoxLayout(widget)
            lay.setContentsMargins(14, 12, 14, 12)
            lay.setSpacing(8)
            col = QVBoxLayout()
            col.setSpacing(4)
            title_row = QHBoxLayout()
            title_text = html.escape(g.title)
            if g.done:
                title_text = f"<s style='color:{theme.TEXT_DIM}'>{title_text}</s>"
            else:
                title_text = f"<b>{title_text}</b>"
            cat = (f"  <span style='color:{theme.TEXT_DIM};font-size:11px'>"
                   f"— {html.escape(g.category)}</span>" if g.category else "")
            title = QLabel(title_text + cat)
            title.setTextFormat(Qt.TextFormat.RichText)
            title.setWordWrap(True)
            title_row.addWidget(title, 1)
            edit_btn = QPushButton("✏️")
            edit_btn.setObjectName("iconBtn")
            edit_btn.setFixedWidth(36)
            edit_btn.setToolTip("ویرایش هدف")
            edit_btn.clicked.connect(lambda _, goal=g: self.edit_goal(goal))
            del_btn = QPushButton("🗑")
            del_btn.setObjectName("iconBtnDanger")
            del_btn.setFixedWidth(36)
            del_btn.setToolTip("حذف هدف")
            del_btn.clicked.connect(lambda _, goal=g: self.delete_goal(goal))
            title_row.addWidget(edit_btn, 0, Qt.AlignmentFlag.AlignTop)
            title_row.addWidget(del_btn, 0, Qt.AlignmentFlag.AlignTop)
            col.addLayout(title_row)
            bar = QProgressBar()
            bar.setValue(100 if g.done else g.progress_pct)
            bar.setFixedHeight(14)
            bar.setTextVisible(False)
            col.addWidget(bar)
            meta = [f"<span style='color:{theme.TEXT};font-weight:700'>{_fa(g.progress_pct)}٪</span>"]
            if g.target_date:
                label, kind = jalali.deadline_label(g.target_date)
                color = {"overdue": theme.RED, "today": theme.ORANGE,
                         "soon": theme.YELLOW}.get(kind, theme.TEXT_DIM)
                meta.append(f"<span style='color:{color}'>⏰ {label} • "
                            f"{jalali.format_jalali(g.target_date)}</span>")
            if g.done:
                meta.append(f"<span style='color:{theme.GREEN}'>✔ محقق شد</span>")
            meta_label = QLabel("  •  ".join(meta))
            meta_label.setTextFormat(Qt.TextFormat.RichText)
            meta_label.setWordWrap(True)
            col.addWidget(meta_label)
            if g.notes:
                notes_label = QLabel(html.escape(g.notes[:160]))
                notes_label.setTextFormat(Qt.TextFormat.PlainText)
                notes_label.setWordWrap(True)
                notes_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
                col.addWidget(notes_label)
            lay.addLayout(col, 1)
            self.goals_list.add_widget_row(item, widget)
        if not self.store.goals:
            item = QListWidgetItem("هنوز هدفی ثبت نشده — اولین هدفت رو اضافه کن! 🎯")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setSizeHint(QSize(0, 80))
            self.goals_list.addItem(item)

    def refresh_missions(self):
        while self.missions_container.count():
            item = self.missions_container.takeAt(0)
            w = item.widget()
            if w is not None:
                # deleteLater تا پردازش رویدادها ویجت قدیمی را روی صفحه باقی می‌گذارد
                # (ردیف‌های تکراری/شبح)؛ اول از والد جدا و مخفی می‌شود.
                w.hide()
                w.setParent(None)
                w.deleteLater()
        if not self.store.missions:
            empty = QLabel("ماموریتی نیست — ماموریت روزانه/هفتگی/ماهانه بساز ⚡")
            empty.setObjectName("dim")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.missions_container.addWidget(empty)
            return
        order = {models.REPEAT_DAILY: 0, models.REPEAT_WEEKLY: 1, models.REPEAT_MONTHLY: 2}
        for m in sorted(self.store.missions,
                        key=lambda x: (x.done, order.get(x.repeat, 3), -x.streak)):
            self.missions_container.addWidget(MissionRow(self, m))
        self.missions_container.addStretch()

    def refresh_achievements(self):
        self.ach_list.clear()
        if not self.store.achievements:
            item = QListWidgetItem("اولین دستاوردت رو ثبت کن! 🏅")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setSizeHint(QSize(0, 80))
            self.ach_list.addItem(item)
            return
        for a in sorted(self.store.achievements,
                        key=lambda x: x.date or _dt.date.min, reverse=True):
            item = QListWidgetItem()
            card = QFrame()
            card.setObjectName("card")
            lay = QVBoxLayout(card)
            lay.setContentsMargins(14, 10, 14, 10)
            lay.setSpacing(4)
            title = QLabel(f"🏅 <b>{html.escape(a.title)}</b>")
            title.setTextFormat(Qt.TextFormat.RichText)
            title.setWordWrap(True)
            lay.addWidget(title)
            meta_parts = []
            if a.date:
                meta_parts.append(f"🗓 {html.escape(jalali.format_jalali(a.date, with_weekday=True))}")
            if a.category:
                meta_parts.append(html.escape(a.category))
            if meta_parts:
                meta = QLabel("  •  ".join(meta_parts))
                meta.setTextFormat(Qt.TextFormat.RichText)
                meta.setWordWrap(True)
                meta.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
                lay.addWidget(meta)
            if a.notes:
                notes = QLabel(a.notes)
                notes.setTextFormat(Qt.TextFormat.PlainText)
                notes.setWordWrap(True)
                notes.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
                lay.addWidget(notes)
            self.ach_list.add_widget_row(item, card)

    # ------------------------------------------------------------ اکشن‌ها

    def add_goal(self):
        dlg = GoalDialog(self, self.store.roadmaps)
        if dlg.exec() and dlg.result_goal:
            self.store.goals.append(dlg.result_goal)
            self.store.save()
            self.refresh_goals()
            self.window.refresh_dashboard()
            self.window.toast.show_message("هدف ثبت شد 🎯")

    def edit_goal(self, goal: models.Goal):
        dlg = GoalDialog(self, self.store.roadmaps, goal=goal)
        if dlg.exec() and dlg.result_goal:
            try:
                idx = self.store.goals.index(goal)
            except ValueError:
                self.refresh_goals()
                return
            updated = dlg.result_goal
            updated.id = goal.id
            updated.done = goal.done
            self.store.goals[idx] = updated
            self.store.save()
            self.refresh_goals()
            self.window.refresh_dashboard()
            self.window.toast.show_message("هدف ویرایش شد ✏️")

    def delete_goal(self, goal: models.Goal):
        if QMessageBox.question(self, "حذف هدف", f"هدف «{goal.title}» حذف شود؟") == \
                QMessageBox.StandardButton.Yes:
            try:
                self.store.goals.remove(goal)
            except ValueError:
                pass
            self.store.save()
            self.refresh_goals()
            self.window.refresh_dashboard()
            self.window.toast.show_message("هدف حذف شد", success=False)

    def add_mission(self):
        title = self.mission_input.text().strip()
        if not title:
            return
        self.store.missions.append(models.Mission(title=title,
                                                  repeat=self.mission_repeat.currentText()))
        self.mission_input.clear()
        self.store.save()
        self.refresh_missions()
        self.window.refresh_dashboard()
        self.window.toast.show_message("ماموریت اضافه شد 🔁")

    def add_achievement(self):
        dlg = AchievementDialog(self)
        if dlg.exec() and dlg.result:
            self.store.achievements.append(dlg.result)
            self.store.save()
            self.refresh_achievements()
            self.window.refresh_dashboard()
            self.window.toast.show_message("دستاورد ثبت شد 🏅")
