"""صفحه ددلاین‌ها — افزودن دستی، ایمپورت از جیسون و سوییچ بین منابع."""
from __future__ import annotations

import datetime as _dt
import html

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidgetItem, QMessageBox, QPushButton, QTextEdit, QVBoxLayout, QWidget,
    QDialog, QFormLayout,
)

from ..core import jalali, models
from . import theme
from .widgets import AutoHeightList, SectionHeader, dialog_buttons, make_card

DUE_CATS = [
    ("📌 دیگر", "#8b91a8"),
    ("🎓 تحصیلی", "#4f8cff"),
    ("✈️ مهاجرت", "#f59e0b"),
    ("💼 کاری", "#7c5cff"),
    ("🗣 آزمون زبان", "#00d4aa"),
]
DUE_CAT_COLORS = dict(DUE_CATS)
SOURCE_TASKS = "تسک‌های رودمپ"


def _fa(text) -> str:
    return jalali.to_persian_digits(str(text))


class DeadlineDialog(QDialog):
    """افزودن/ویرایش ددلاین دستی یا فایلی."""

    def __init__(self, parent, deadline: models.Deadline | None = None):
        super().__init__(parent)
        self._deadline = deadline
        self.setWindowTitle("ویرایش ددلاین" if deadline else "ددلاین جدید")
        self.setMinimumWidth(430)
        self.result: models.Deadline | None = None

        form = QFormLayout(self)
        self.title_input = QLineEdit(deadline.title if deadline else "")
        self.title_input.setPlaceholderText("مثال: ارسال مدرک زبان به uni-assist")
        form.addRow("عنوان:", self.title_input)

        self.date_input = QLineEdit()
        self.date_input.setPlaceholderText("۱۴۰۵/۰۸/۱۵ یا 2026-11-05")
        if deadline and deadline.date:
            self.date_input.setText(jalali.format_jalali(deadline.date))
        form.addRow("تاریخ (شمسی یا میلادی):", self.date_input)
        self._date_hint = QLabel("")
        self._date_hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        self._date_hint.setWordWrap(True)
        form.addRow("", self._date_hint)
        self.date_input.textChanged.connect(self._update_date_hint)

        self.cat_input = QComboBox()
        self.cat_input.setEditable(True)
        for label, _ in DUE_CATS:
            self.cat_input.addItem(label)
        if deadline and deadline.category:
            self.cat_input.setCurrentText(deadline.category)
        form.addRow("دسته:", self.cat_input)

        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(60)
        if deadline:
            self.notes_input.setPlainText(deadline.notes)
        form.addRow("یادداشت:", self.notes_input)

        form.addRow(dialog_buttons(self, "ذخیره", "انصراف"))
        self._update_date_hint()

    def _update_date_hint(self):
        raw = self.date_input.text().strip()
        if not raw:
            self._date_hint.setText("مثال: ۱۴۰۵/۰۸/۱۵ یا 2026-11-05")
            self._date_hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
            return
        date = jalali.parse_deadline(raw)
        if date:
            self._date_hint.setText(f"✓ {jalali.format_jalali(date, with_weekday=True)}")
            self._date_hint.setStyleSheet(f"color:{theme.GREEN}; font-size:11px;")
        else:
            self._date_hint.setText("✗ تاریخ نامعتبر است")
            self._date_hint.setStyleSheet(f"color:{theme.RED}; font-size:11px;")

    def accept(self):
        title = self.title_input.text().strip()
        date = jalali.parse_deadline(self.date_input.text().strip())
        if not title:
            QMessageBox.warning(self, "خطا", "عنوان ددلاین خالی است.")
            self.title_input.setFocus()
            return
        if not date:
            QMessageBox.warning(self, "خطا",
                                "تاریخ معتبر نیست — مثال: ۱۴۰۵/۰۸/۱۵ یا 2026-11-05")
            self.date_input.setFocus()
            return
        self.result = models.Deadline(
            id=self._deadline.id if self._deadline else models._uid(),
            title=title,
            date=date,
            source=self._deadline.source if self._deadline else models.SOURCE_MANUAL,
            kind=self._deadline.kind if self._deadline else "manual",
            category=self.cat_input.currentText().strip(),
            notes=self.notes_input.toPlainText().strip(),
            done=self._deadline.done if self._deadline else False,
        )
        super().accept()


class DeadlinesPage(QWidget):
    """صفحه مدیریت ددلاین‌ها با فیلتر منبع."""

    SOURCE_ALL = "همه"

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        self._build()

    # ------------------------------------------------------------ UI

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(12)

        header = SectionHeader("⏰ ددلاین‌ها",
                               "همه سررسیدها یک‌جا — دستی، ایمپورت جیسون و تسک‌های رودمپ")
        self.btn_add = header.add_button("➕ ددلاین جدید")
        self.btn_add.clicked.connect(self.add_deadline)
        self.btn_import = header.add_button("📥 ایمپورت جیسون", "")
        self.btn_import.clicked.connect(self.import_json)
        outer.addWidget(header)

        # نوار فیلتر منبع
        bar = QFrame()
        bar.setObjectName("card")
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(14, 10, 14, 10)
        bar_lay.setSpacing(10)
        bar_lay.addWidget(QLabel("نمایش:"))
        self.source_combo = QComboBox()
        self.source_combo.setMinimumWidth(220)
        self.source_combo.currentIndexChanged.connect(lambda _: self.refresh_list())
        bar_lay.addWidget(self.source_combo)
        bar_lay.addStretch()
        self.summary_label = QLabel()
        self.summary_label.setObjectName("accent")
        bar_lay.addWidget(self.summary_label)
        outer.addWidget(bar)

        self.list = AutoHeightList()
        self.list.setSpacing(6)
        outer.addWidget(self.list, 1)

    # ------------------------------------------------------------ رفرش

    def refresh(self):
        self.refresh_sources()
        self.refresh_list()

    def refresh_sources(self):
        keep = self.source_combo.currentData() if self.source_combo.count() else self.SOURCE_ALL
        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        total = len(self.store.all_deadlines())
        self.source_combo.addItem(f"🗂 همه ({_fa(total)})", self.SOURCE_ALL)
        for src in self.store.deadline_sources()[1:]:
            self.source_combo.addItem(f"▪ {src}", src)
        idx = self.source_combo.findData(keep)
        self.source_combo.setCurrentIndex(max(0, idx))
        self.source_combo.blockSignals(False)

    def _current_filter(self) -> str:
        data = self.source_combo.currentData()
        return data if data else self.SOURCE_ALL

    def _filtered(self) -> list[dict]:
        wanted = self._current_filter()
        items = self.store.all_deadlines()
        if wanted == self.SOURCE_ALL:
            return items
        if wanted == models.SOURCE_MANUAL:
            return [d for d in items if d["kind"] == "manual"]
        if wanted == SOURCE_TASKS:
            return [d for d in items if d["kind"] == "task"]
        return [d for d in items if d["kind"] == "file" and d["source"] == wanted]

    def refresh_list(self):
        self.list.clear()
        items = self._filtered()
        today = _dt.date.today()

        overdue = [d for d in items if not d["done"] and d["date"] < today]
        soon = [d for d in items if not d["done"] and 0 <= (d["date"] - today).days <= 7]
        closed = [d for d in items if d["done"]]
        self.summary_label.setText(
            f"🔴 {_fa(len(overdue))} گذشته  •  🟠 {_fa(len(soon))} در ۷ روز آینده  •  "
            f"✅ {_fa(len(closed))} بسته‌شده  •  مجموع {_fa(len(items))}")

        for d in items:
            item = QListWidgetItem()
            widget = self._row(d)
            self.list.add_widget_row(item, widget)
        if not items:
            item = QListWidgetItem(
                "این منبع ددلاینی ندارد — با «➕ ددلاین جدید» یا «📥 ایمپورت جیسون» شروع کن")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setSizeHint(QSize(0, 70))
            self.list.addItem(item)

    def _row(self, d: dict) -> QFrame:
        widget = QFrame()
        widget.setObjectName("card")
        lay = QHBoxLayout(widget)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(6)

        color = DUE_CAT_COLORS.get(d["category"], theme.ACCENT)
        if d["kind"] == "task":
            color = theme.TEXT_DIM

        col = QVBoxLayout()
        col.setSpacing(3)
        icon = {"manual": "✍️", "file": "📄", "task": "🗺"}.get(d["kind"], "⏰")
        title_text = html.escape(d["title"])
        if d["done"]:
            title_text = f"<s style='color:{theme.TEXT_DIM}'>{title_text}</s>"
        else:
            title_text = f"<b>{title_text}</b>"
        title_bits = f"<span style='color:{color}; font-size:14px'>{icon}</span> {title_text}"
        if d["category"]:
            title_bits += (f"  <span style='color:{theme.TEXT_DIM}; font-size:11px'>"
                           f"— {html.escape(d['category'])}</span>")
        title = QLabel(title_bits)
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setWordWrap(True)

        label, kind = jalali.deadline_label(d["date"])
        badge_color = {"overdue": theme.RED, "today": theme.ORANGE,
                       "soon": theme.YELLOW}.get(kind, theme.TEXT_DIM)
        if d["done"]:
            badge_color = theme.GREEN
            label = "بسته‌شده"
        src_icon = {"manual": "دستی", "file": f"فایل: {d['source']}",
                    "task": f"رودمپ: {d['source']}"}.get(d["kind"], d["source"])
        meta_bits = (
            f"<span style='color:{badge_color}; font-weight:700'>⏰ {label}</span>"
            f"  •  {jalali.format_jalali(d['date'])}"
            f"  •  <span style='color:{theme.TEXT_DIM}; font-size:11px'>"
            f"📥 {html.escape(src_icon)}</span>")
        meta = QLabel(meta_bits)
        meta.setTextFormat(Qt.TextFormat.RichText)
        meta.setWordWrap(True)
        col.addWidget(title)
        col.addWidget(meta)
        if d["notes"]:
            notes = QLabel(html.escape(d["notes"][:140]))
            notes.setTextFormat(Qt.TextFormat.PlainText)
            notes.setWordWrap(True)
            notes.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
            col.addWidget(notes)
        lay.addLayout(col, 1)

        if d["kind"] != "task":
            done_btn = QPushButton("✅" if d["done"] else "⬜")
            done_btn.setObjectName("iconBtn")
            done_btn.setFixedWidth(36)
            done_btn.setToolTip("تغییر وضعیت انجام")
            done_btn.clicked.connect(lambda _, obj=d["obj"]: self.toggle_done(obj))
            edit_btn = QPushButton("✏️")
            edit_btn.setObjectName("iconBtn")
            edit_btn.setFixedWidth(36)
            edit_btn.setToolTip("ویرایش ددلاین")
            edit_btn.clicked.connect(lambda _, obj=d["obj"]: self.edit_deadline(obj))
            del_btn = QPushButton("🗑")
            del_btn.setObjectName("iconBtnDanger")
            del_btn.setFixedWidth(36)
            del_btn.setToolTip("حذف ددلاین")
            del_btn.clicked.connect(lambda _, obj=d["obj"]: self.delete_deadline(obj))
            lay.addWidget(done_btn, 0, Qt.AlignmentFlag.AlignTop)
            lay.addWidget(edit_btn, 0, Qt.AlignmentFlag.AlignTop)
            lay.addWidget(del_btn, 0, Qt.AlignmentFlag.AlignTop)
        else:
            tag = QLabel("فقط نمایش\nاز تسک رودمپ")
            tag.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:10px;")
            tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(tag, 0, Qt.AlignmentFlag.AlignTop)
        return widget

    # ------------------------------------------------------------ اکشن‌ها

    def add_deadline(self):
        dlg = DeadlineDialog(self)
        if dlg.exec() and dlg.result:
            self.store.deadlines.append(dlg.result)
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("ددلاین ثبت شد ⏰")

    def edit_deadline(self, deadline: models.Deadline):
        dlg = DeadlineDialog(self, deadline=deadline)
        if dlg.exec() and dlg.result:
            try:
                idx = self.store.deadlines.index(deadline)
            except ValueError:
                self.refresh()
                return
            dlg.result.id = deadline.id
            dlg.result.done = deadline.done
            self.store.deadlines[idx] = dlg.result
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("ددلاین ویرایش شد ✏️")

    def toggle_done(self, deadline: models.Deadline):
        deadline.done = not deadline.done
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        if deadline.done:
            self.window.toast.show_message("مبارکه! یک سررسید بسته شد 🎉")

    def delete_deadline(self, deadline: models.Deadline):
        if QMessageBox.question(self, "حذف ددلاین",
                                f"«{deadline.title}» حذف شود؟") == QMessageBox.StandardButton.Yes:
            try:
                self.store.deadlines.remove(deadline)
            except ValueError:
                pass
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("ددلاین حذف شد", success=False)

    def import_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "انتخاب فایل جیسون ددلاین", "",
                                              "JSON (*.json)")
        if not path:
            return
        try:
            added = self.store.import_deadlines_file(path)
        except Exception as e:
            QMessageBox.critical(self, "خطای ایمپورت", str(e))
            return
        self.store.save()
        # نمایش منبع تازه‌ایمپورت‌شده
        self.refresh_sources()
        new_source = self.store.deadline_source_for(path)
        idx = self.source_combo.findData(new_source)
        if idx >= 0:
            self.source_combo.blockSignals(True)
            self.source_combo.setCurrentIndex(idx)
            self.source_combo.blockSignals(False)
        self.refresh_list()
        self.window.refresh_dashboard()
        self.window.toast.show_message(
            f"{_fa(added)} ددلاین ایمپورت شد 📥")
