"""صفحه رودمپ — چند رودمپ با سوییچ، درخت فاز/تسک و ادیتور کامل تسک."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QColor, QFont
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox,
    QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter,
    QTextEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QFrame,
)

from ..core import models, jalali
from . import theme
from .widgets import SectionHeader, dialog_buttons, make_card

STATUS_ICONS = {
    models.STATUS_DONE: "✅",
    models.STATUS_IN_PROGRESS: "🔄",
    models.STATUS_NOT_DONE: "⬜",
}


def phase_colors() -> list[str]:
    """رنگ‌های چرخشی فازها و رودمپ‌های جدید بر اساس تم فعال."""
    return list(getattr(theme, "PHASE_COLORS", [theme.ACCENT, theme.ACCENT_2]))


def status_color(status: str) -> str:
    return {
        models.STATUS_DONE: theme.GREEN,
        models.STATUS_IN_PROGRESS: theme.ORANGE,
        models.STATUS_NOT_DONE: theme.TEXT_DIM,
    }.get(status, theme.TEXT_DIM)


def _fa(text) -> str:
    return jalali.to_persian_digits(str(text))


class TaskDialog(QDialog):
    """افزودن/ویرایش تسک."""

    def __init__(self, parent, phases: list[str], task: models.Task | None = None,
                 default_phase: str = ""):
        super().__init__(parent)
        self._task = task
        self.setWindowTitle("ویرایش تسک" if task else "افزودن تسک جدید")
        self.setMinimumWidth(430)
        self.result_task: models.Task | None = None

        form = QFormLayout(self)
        self.phase_input = QComboBox()
        self.phase_input.setEditable(True)
        self.phase_input.addItems(phases)
        if default_phase:
            self.phase_input.setCurrentText(default_phase)
        elif task and task.phase:
            self.phase_input.setCurrentText(task.phase)
        form.addRow("فاز:", self.phase_input)

        self.activity_input = QLineEdit(task.activity if task else "")
        self.activity_input.setPlaceholderText("مثال: یادگیری Airflow — ساخت DAG")
        form.addRow("عنوان فعالیت:", self.activity_input)

        self.category_input = QLineEdit(task.category if task else "")
        self.category_input.setPlaceholderText("مثال: 🗣 زبان یا 💼 شغل")
        form.addRow("دسته‌بندی:", self.category_input)

        self.status_input = QComboBox()
        for s, lbl in models.STATUS_LABELS.items():
            self.status_input.addItem(lbl, s)
        if task:
            idx = self.status_input.findData(models.normalize_status(task.status))
            self.status_input.setCurrentIndex(max(0, idx))
        form.addRow("وضعیت:", self.status_input)

        self.progress_input = QSpinBox()
        self.progress_input.setRange(0, 100)
        self.progress_input.setSuffix("٪")
        self.progress_input.setValue(task.progress_pct if task else 0)
        form.addRow("پیشرفت دستی:", self.progress_input)
        self.status_input.currentIndexChanged.connect(self._on_status_changed)
        self._on_status_changed(self.status_input.currentIndex())

        self.deadline_input = QLineEdit()
        self.deadline_input.setPlaceholderText("مثال: ۱۴۰۵/۰۸/۲۰ (خالی = بدون ددلاین)")
        self.deadline_input.setToolTip("تاریخ شمسی (۱۴۰۵/۰۸/۲۰) یا میلادی (2026-11-05)")
        if task and task.deadline:
            self.deadline_input.setText(jalali.format_jalali(task.deadline))
        form.addRow("ددلاین:", self.deadline_input)

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("یادداشت…")
        self.notes_input.setMaximumHeight(70)
        if task:
            self.notes_input.setPlainText(task.notes)
        form.addRow("یادداشت:", self.notes_input)

        form.addRow(dialog_buttons(self, "ذخیره", "انصراف"))

    def _on_status_changed(self, _index: int):
        status = self.status_input.currentData()
        if status == models.STATUS_DONE:
            self.progress_input.setValue(100)
            self.progress_input.setEnabled(False)
            self.progress_input.setToolTip("تسک انجام‌شده همیشه ۱۰۰٪ است")
        elif status == models.STATUS_NOT_DONE:
            self.progress_input.setValue(0)
            self.progress_input.setEnabled(False)
            self.progress_input.setToolTip("تسک شروع‌نشده ۰٪ است")
        else:
            self.progress_input.setEnabled(True)
            self.progress_input.setToolTip("درصد پیشرفت دستی (۰ تا ۱۰۰)")

    def accept(self):
        activity = self.activity_input.text().strip()
        if not activity:
            QMessageBox.warning(self, "خطا", "عنوان فعالیت نمی‌تواند خالی باشد.")
            self.activity_input.setFocus()
            return
        has_deadline = bool(self.deadline_input.text().strip())
        deadline = jalali.parse_deadline(self.deadline_input.text().strip())
        if has_deadline and deadline is None:
            QMessageBox.warning(
                self, "تاریخ نامعتبر",
                "ددلاین واردشده معتبر نیست.\nمثال: ۱۴۰۵/۰۸/۲۰ یا 2026-11-05")
            self.deadline_input.setFocus()
            return
        status = models.normalize_status(self.status_input.currentData())
        progress = self.progress_input.value()
        if status == models.STATUS_DONE:
            progress = 100
        elif status == models.STATUS_NOT_DONE:
            progress = 0
        self.result_task = models.Task(
            id=self._task.id if self._task else models._uid(),
            created_at=self._task.created_at if self._task else "",
            phase=self.phase_input.currentText().strip() or "بدون فاز",
            activity=activity,
            category=self.category_input.text().strip(),
            status=status,
            progress_pct=progress,
            deadline=deadline,
            notes=self.notes_input.toPlainText().strip(),
        )
        super().accept()


class RoadmapPage(QWidget):
    """صفحه مدیریت رودمپ‌ها."""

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

        header = SectionHeader("🗺 نقشه‌های راه", "رودمپ‌های آموزشی و مهاجرت — سوییچ، ویرایش و پیشرفت")
        self.btn_add_task = header.add_button("➕ تسک جدید")
        self.btn_add_task.clicked.connect(self.add_task)
        self.btn_add_phase = header.add_button("🏗 فاز جدید", "")
        self.btn_add_phase.clicked.connect(self.add_phase)
        outer.addWidget(header)

        # نوار رودمپ‌ها — دو ردیفی تا در عرض کم (۱۱۲۰) چیزی سرریز نکند
        bar = QFrame()
        bar.setObjectName("card")
        bar_lay = QVBoxLayout(bar)
        bar_lay.setContentsMargins(14, 10, 14, 10)
        bar_lay.setSpacing(8)

        row1 = QHBoxLayout()
        row1.setSpacing(10)
        row1.addWidget(QLabel("رودمپ فعال:"))
        self.roadmap_combo = QComboBox()
        self.roadmap_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.roadmap_combo.setMinimumContentsLength(14)
        self.roadmap_combo.setMinimumWidth(190)
        self.roadmap_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.roadmap_combo.currentIndexChanged.connect(self.on_roadmap_switched)
        row1.addWidget(self.roadmap_combo, 1)
        self.rm_progress_label = QLabel()
        self.rm_progress_label.setObjectName("accent")
        row1.addWidget(self.rm_progress_label)
        bar_lay.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(10)
        btn_manage = QPushButton("⚙️ مدیریت رودمپ‌ها")
        btn_manage.clicked.connect(self.manage_roadmaps)
        row2.addWidget(btn_manage)
        btn_import = QPushButton("📥 ایمپورت از جیسون")
        btn_import.clicked.connect(self.import_json)
        row2.addWidget(btn_import)
        btn_export = QPushButton("💾 خروجی")
        btn_export.clicked.connect(self.export_current)
        row2.addWidget(btn_export)
        row2.addStretch()
        bar_lay.addLayout(row2)

        outer.addWidget(bar)

        # بدنه: درخت + پنل جزئیات
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(10)

        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(8)

        filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 جستجو در فعالیت‌ها…")
        self.search_input.textChanged.connect(self.refresh_tree)
        filter_row.addWidget(self.search_input, 2)
        self.status_filter = QComboBox()
        self.status_filter.addItems(["همه وضعیت‌ها", "انجام شد", "در حال انجام", "شروع نشده"])
        self.status_filter.currentIndexChanged.connect(self.refresh_tree)
        filter_row.addWidget(self.status_filter, 1)
        left_lay.addLayout(filter_row)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["فعالیت", "دسته", "وضعیت", "پیشرفت", "ددلاین"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setRootIsDecorated(True)
        # ستون فعالیت کشسان؛ بقیه عرض ثابت و جمع‌وجور تا در عرض ۱۱۲۰ هم عنوان‌ها جا شوند
        tree_header = self.tree.header()
        tree_header.setStretchLastSection(False)
        tree_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col, width in ((1, 98), (2, 118), (3, 62), (4, 92)):
            tree_header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self.tree.setColumnWidth(col, width)
        self.tree.setIndentation(14)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.context_menu)
        self.tree.itemDoubleClicked.connect(self.edit_task)
        left_lay.addWidget(self.tree)

        splitter.addWidget(left)

        # پنل پیشرفت فازها
        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        card, card_lay = make_card()
        card_lay.addWidget(QLabel("📈 پیشرفت فازها"))
        self.phase_scroll = QScrollArea()
        self.phase_scroll.setWidgetResizable(True)
        self.phase_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.phase_widget = QWidget()
        self.phase_lay = QVBoxLayout(self.phase_widget)
        self.phase_lay.setSpacing(10)
        self.phase_scroll.setWidget(self.phase_widget)
        card_lay.addWidget(self.phase_scroll)
        right_lay.addWidget(card)
        right.setFixedWidth(240)
        splitter.addWidget(right)
        splitter.setSizes([900, 240])

        outer.addWidget(splitter, 1)

    # ------------------------------------------------------------ داده

    def current_roadmap(self) -> models.Roadmap | None:
        return self.store.active_roadmap()

    def refresh(self):
        st = self.store
        self.roadmap_combo.blockSignals(True)
        self.roadmap_combo.clear()
        for rm in st.roadmaps:
            stats = rm.stats()
            prog = _fa(f"{stats['progress']:.0f}")
            self.roadmap_combo.addItem(
                f"{rm.icon} {rm.name}  ({prog}٪)", rm.id)
        current = self.current_roadmap()
        idx = self.roadmap_combo.findData(current.id) if current else -1
        self.roadmap_combo.setCurrentIndex(max(0, idx))
        self.roadmap_combo.blockSignals(False)
        self.refresh_tree()
        self.refresh_phase_panel()

    def on_roadmap_switched(self, index: int):
        rid = self.roadmap_combo.itemData(index)
        if not rid:
            return
        if rid != self.store.settings.get("active_roadmap_id"):
            self.store.set_active_roadmap(rid)
            self.store.save()
        self.refresh_tree()
        self.refresh_phase_panel()
        self.window.refresh_dashboard()

    def refresh_tree(self):
        self.tree.clear()
        rm = self.current_roadmap()
        if not rm:
            self.rm_progress_label.setText("رودمپی وجود ندارد — از «📥 ایمپورت» شروع کن")
            placeholder = QTreeWidgetItem(["هنوز رودمپی نداری — «📥 ایمپورت از جیسون» یا «⚙️ مدیریت رودمپ‌ها»"])
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.tree.addTopLevelItem(placeholder)
            return
        stats = rm.stats()
        prog = _fa(f"{stats['progress']:.0f}")
        self.rm_progress_label.setText(
            f"{rm.icon} {rm.name}: {prog}٪  "
            f"({_fa(stats['done'])}/{_fa(stats['total'])})")

        search = self.search_input.text().strip().lower()
        status_map = {1: models.STATUS_DONE, 2: models.STATUS_IN_PROGRESS,
                      3: models.STATUS_NOT_DONE}
        wanted = status_map.get(self.status_filter.currentIndex())
        filtering = bool(search) or wanted is not None

        bold = QFont()
        bold.setBold(True)
        for phase in rm.phases:
            p_tasks = [
                t for t in phase.tasks
                if (not search
                    or search in t.activity.lower()
                    or search in t.category.lower()
                    or search in t.notes.lower())
                and (wanted is None or t.status == wanted)
            ]
            if filtering and not p_tasks:
                continue
            phase_pct = _fa(f"{phase.progress():.0f}")
            root = QTreeWidgetItem([
                f"{phase.name}  ({_fa(len(phase.tasks))} تسک)",
                "", "", phase_pct + "٪", ""])
            root.setFont(0, bold)
            root.setData(0, Qt.ItemDataRole.UserRole, ("phase", phase.name))
            root.setData(0, Qt.ItemDataRole.ToolTipRole,
                         "کلیک راست: افزودن تسک / تغییر نام / حذف فاز")
            self.tree.addTopLevelItem(root)

            for t in p_tasks:
                item = QTreeWidgetItem([
                    t.activity,
                    t.category or "—",
                    "",
                    _fa(t.effective_progress()) + "٪",
                    jalali.format_jalali(t.deadline) if t.deadline else "—",
                ])
                item.setData(0, Qt.ItemDataRole.UserRole, ("task", t.id))
                item.setData(0, Qt.ItemDataRole.ToolTipRole,
                             (t.notes + "\n" if t.notes else "")
                             + "کلیک راست: ویرایش / تغییر وضعیت / حذف")
                root.addChild(item)
                status = models.normalize_status(t.status)
                icon = STATUS_ICONS.get(status, "⬜")
                item.setText(2, f"{icon} {models.STATUS_LABELS.get(status, status)}")
                item.setForeground(2, QColor(status_color(status)))
                if status == models.STATUS_DONE:
                    item.setForeground(0, QColor(theme.TEXT_DIM))
            root.setExpanded(True)

        if self.tree.topLevelItemCount() == 0:
            if filtering:
                text = "چیزی با این فیلتر/جستجو پیدا نشد"
            elif not rm.phases:
                text = "این رودمپ هنوز فازی ندارد — «🏗 فاز جدید» یا «➕ تسک جدید»"
            else:
                text = "این رودمپ هنوز تسکی ندارد — «➕ تسک جدید»"
            placeholder = QTreeWidgetItem([text])
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.tree.addTopLevelItem(placeholder)

    def refresh_phase_panel(self):
        while self.phase_lay.count():
            item = self.phase_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                # بدون جداکردن فوری از والد، تا اجرای DeferredDelete ویجت‌های
                # قبلی با geometry قدیمی روی پنل باقی می‌مانند و تکراری دیده می‌شوند.
                w.hide()
                w.setParent(None)
                w.deleteLater()
        rm = self.current_roadmap()
        if not rm:
            empty = QLabel("رودمپی ثبت نشده")
            empty.setObjectName("dim")
            self.phase_lay.addWidget(empty)
            return
        if not rm.phases:
            empty = QLabel("فازی ثبت نشده")
            empty.setObjectName("dim")
            self.phase_lay.addWidget(empty)
            return
        for phase in rm.phases:
            row = QWidget()
            lay = QVBoxLayout(row)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(4)
            title = QLabel(phase.name)
            title.setWordWrap(True)
            title.setStyleSheet("font-weight: 700;")
            prog = phase.progress()
            prog_txt = _fa(f"{prog:.0f}")
            sub = QLabel(f"{prog_txt}٪ • {_fa(len(phase.tasks))} تسک")
            sub.setObjectName("dim")
            bar = QProgressBar()
            bar.setValue(int(round(prog)))
            bar.setTextVisible(False)
            lay.addWidget(title)
            lay.addWidget(sub)
            lay.addWidget(bar)
            self.phase_lay.addWidget(row)
        self.phase_lay.addStretch()

    # ------------------------------------------------------------ اکشن‌ها

    def add_task(self, phase_name: str | None = None):
        rm = self.current_roadmap()
        if not rm:
            QMessageBox.information(self, "رودمپ ندارید",
                                    "اول یک رودمپ بسازید یا ایمپورت کنید.")
            return
        default_phase = phase_name or (rm.phases[0].name if rm.phases else "")
        dlg = TaskDialog(self, [p.name for p in rm.phases], default_phase=default_phase)
        if dlg.exec() and dlg.result_task:
            task = dlg.result_task
            phase = rm.phase_by_name(task.phase) or rm.add_phase(task.phase)
            phase.tasks.append(task)
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("تسک اضافه شد ✅")

    def add_phase(self):
        rm = self.current_roadmap()
        if not rm:
            QMessageBox.information(self, "رودمپ ندارید",
                                    "اول یک رودمپ بسازید یا ایمپورت کنید.")
            return
        name, ok = QInputDialog.getText(self, "فاز جدید", "نام فاز:")
        name = (name or "").strip()
        if not ok or not name:
            return
        if rm.phase_by_name(name):
            self.window.toast.show_message("فازی با این نام از قبل وجود دارد", success=False)
            return
        rm.add_phase(name)
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        self.window.toast.show_message("فاز اضافه شد 🏗")

    def rename_phase(self, old_name: str):
        rm = self.current_roadmap()
        phase = rm.phase_by_name(old_name) if rm else None
        if not phase:
            return
        name, ok = QInputDialog.getText(self, "تغییر نام فاز", "نام جدید:", text=phase.name)
        name = (name or "").strip()
        if not ok or not name or name == phase.name:
            return
        if rm.phase_by_name(name):
            self.window.toast.show_message("فازی با این نام از قبل وجود دارد", success=False)
            return
        phase.name = name
        for t in phase.tasks:
            t.phase = name
        self.store.save()
        self.refresh()
        self.window.toast.show_message("نام فاز تغییر کرد ✏️")

    def delete_phase(self, name: str):
        rm = self.current_roadmap()
        phase = rm.phase_by_name(name) if rm else None
        if not phase:
            return
        extra = f" و {_fa(len(phase.tasks))} تسک داخلش" if phase.tasks else ""
        if QMessageBox.question(
                self, "حذف فاز",
                f"فاز «{phase.name}»{extra} حذف شود؟") != QMessageBox.StandardButton.Yes:
            return
        rm.phases.remove(phase)
        for i, p in enumerate(rm.phases):
            p.order = i
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        self.window.toast.show_message("فاز حذف شد", success=False)

    def _find_task(self, tid: str) -> tuple[models.Phase | None, models.Task | None]:
        rm = self.current_roadmap()
        if not rm:
            return None, None
        for p in rm.phases:
            for t in p.tasks:
                if t.id == tid:
                    return p, t
        return None, None

    def _selected_task(self) -> tuple[models.Phase | None, models.Task | None]:
        item = self.tree.currentItem()
        if not item:
            return None, None
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data or data[0] != "task":
            return None, None
        return self._find_task(data[1])

    def edit_task(self, item=None, _col=0):
        rm = self.current_roadmap()
        if not rm:
            return
        target = item if isinstance(item, QTreeWidgetItem) else self.tree.currentItem()
        if target is None:
            return
        data = target.data(0, Qt.ItemDataRole.UserRole)
        if not data or data[0] != "task":
            return  # دابل‌کلیک روی ردیف فاز نباید تسکی را باز کند
        phase, task = self._find_task(data[1])
        if not task or phase is None:
            return
        dlg = TaskDialog(self, [p.name for p in rm.phases], task=task, default_phase=task.phase)
        if dlg.exec() and dlg.result_task:
            new = dlg.result_task
            if new.phase != phase.name:
                phase.tasks.remove(task)
                target_phase = rm.phase_by_name(new.phase) or rm.add_phase(new.phase)
                target_phase.tasks.append(new)
            else:
                idx = phase.tasks.index(task)
                phase.tasks[idx] = new
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("تسک به‌روزرسانی شد ✅")

    def toggle_done(self):
        phase, task = self._selected_task()
        if not task:
            return
        if task.is_done:
            task.status = models.STATUS_NOT_DONE
            task.progress_pct = 0
        else:
            task.status = models.STATUS_DONE
            task.progress_pct = 100
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        self.window.toast.show_message(
            "تسک انجام شد ✅" if task.is_done else "تسک به شروع‌نشده برگشت")

    def delete_task(self):
        phase, task = self._selected_task()
        if task and QMessageBox.question(
                self, "حذف تسک",
                f"«{task.activity}» حذف شود؟") == QMessageBox.StandardButton.Yes:
            phase.tasks.remove(task)
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("تسک حذف شد", success=False)

    def context_menu(self, pos):
        item = self.tree.itemAt(pos)
        if item is None:
            return
        self.tree.setCurrentItem(item)
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        kind, value = data
        menu = QMenu(self)
        if kind == "task":
            act_edit = menu.addAction("✏️ ویرایش")
            act_toggle = menu.addAction("🔄 تغییر وضعیت (انجام شد / شروع نشده)")
            menu.addSeparator()
            act_del = menu.addAction("🗑 حذف تسک")
            chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
            if chosen == act_edit:
                self.edit_task(item)
            elif chosen == act_toggle:
                self.toggle_done()
            elif chosen == act_del:
                self.delete_task()
        elif kind == "phase":
            act_add = menu.addAction("➕ افزودن تسک به این فاز")
            act_rename = menu.addAction("✏️ تغییر نام فاز")
            menu.addSeparator()
            act_delete = menu.addAction("🗑 حذف فاز")
            chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
            if chosen == act_add:
                self.add_task(phase_name=value)
            elif chosen == act_rename:
                self.rename_phase(value)
            elif chosen == act_delete:
                self.delete_phase(value)

    def manage_roadmaps(self):
        rm = self.current_roadmap()
        menu = QMenu(self)
        act_new = menu.addAction("➕ رودمپ خالی جدید")
        act_new.triggered.connect(self.new_empty_roadmap)
        act_dup = menu.addAction("📄 کپی رودمپ فعال")
        act_dup.triggered.connect(self.duplicate_current)
        act_rename = menu.addAction("✏️ تغییر نام فعال")
        act_rename.triggered.connect(self.rename_current)
        menu.addSeparator()
        act_del = menu.addAction("🗑 حذف رودمپ فعال")
        act_del.triggered.connect(self.delete_current)
        for act in (act_dup, act_rename, act_del):
            act.setEnabled(rm is not None)
        menu.exec(self.cursor().pos())

    def new_empty_roadmap(self):
        name, ok = QInputDialog.getText(self, "رودمپ جدید", "نام رودمپ:")
        name = (name or "").strip()
        if not ok or not name:
            return
        if any(r.name == name for r in self.store.roadmaps):
            self.window.toast.show_message("رودمپی با این نام از قبل وجود دارد", success=False)
            return
        colors = phase_colors()
        rm = models.Roadmap(name=name, icon="🚀",
                            color=colors[len(self.store.roadmaps) % len(colors)])
        self.store.add_roadmap(rm)
        self.store.set_active_roadmap(rm.id)
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        self.window.toast.show_message(f"رودمپ «{name}» ساخته شد 🚀")

    def duplicate_current(self):
        rm = self.current_roadmap()
        if rm:
            copy = self.store.duplicate_roadmap(rm.id)
            if copy:
                self.store.set_active_roadmap(copy.id)
                self.store.save()
                self.refresh()
                self.window.refresh_dashboard()
                self.window.toast.show_message(f"کپی «{copy.name}» ساخته شد ✅")

    def rename_current(self):
        rm = self.current_roadmap()
        if rm:
            name, ok = QInputDialog.getText(self, "تغییر نام", "نام جدید:", text=rm.name)
            name = (name or "").strip()
            if ok and name and name != rm.name:
                if any(r.id != rm.id and r.name == name for r in self.store.roadmaps):
                    self.window.toast.show_message("رودمپی با این نام از قبل وجود دارد", success=False)
                    return
                rm.name = name
                self.store.save()
                self.refresh()
                self.window.refresh_dashboard()
                self.window.toast.show_message("نام رودمپ تغییر کرد ✏️")

    def delete_current(self):
        rm = self.current_roadmap()
        if rm and QMessageBox.question(
                self, "حذف رودمپ",
                f"رودمپ «{rm.name}» با تمام تسک‌هایش حذف شود؟") == QMessageBox.StandardButton.Yes:
            self.store.remove_roadmap(rm.id)
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("رودمپ حذف شد", success=False)

    def import_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "انتخاب فایل جیسون", "", "JSON (*.json)")
        if not path:
            return
        before = {r.id for r in self.store.roadmaps}
        try:
            result = self.store.import_external_file(path)
        except Exception as e:
            QMessageBox.critical(self, "خطای ایمپورت", str(e))
            return
        if result["kind"] == "university":
            self.window.toast.show_message(f"دانشگاه ایمپورت شد — {result['detail']} ✅")
        else:
            new = next((r for r in self.store.roadmaps if r.id not in before), None)
            if new:
                self.store.set_active_roadmap(new.id)
            self.window.toast.show_message(f"رودمپ ایمپورت شد — {result['detail']} ✅")
        self.store.save()
        self.window.reload_all()

    def export_current(self):
        rm = self.current_roadmap()
        if not rm:
            return
        default = f"{rm.name}.json"
        path, _ = QFileDialog.getSaveFileName(self, "خروجی رودمپ", default, "JSON (*.json)")
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            compat = self.store.export_roadmap(rm.id, path)
            self.window.toast.show_message(f"خروجی ذخیره شد ({compat}) ✅")
        except Exception as e:
            QMessageBox.critical(self, "خطا", f"ذخیره خروجی ناموفق بود:\n{e}")
