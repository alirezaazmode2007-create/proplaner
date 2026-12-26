"""صفحه دانشگاه — مدیریت ترم‌ها و دروس با معدل وزنی و نمودارها."""
from __future__ import annotations

import datetime as _dt

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDoubleSpinBox,
    QFileDialog, QFormLayout, QHBoxLayout, QHeaderView, QInputDialog,
    QLabel, QListWidget, QMessageBox, QPushButton, QSizePolicy, QSpinBox,
    QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..core import models, jalali
from . import charts, theme
from .widgets import KpiCard, SectionHeader, dialog_buttons, make_card

GRADE_COLORS = [
    (17.0, theme.GREEN),
    (14.0, "#fbbf24"),
    (10.0, theme.ORANGE),
    (-1, theme.RED),
]


def _fa(text) -> str:
    return jalali.to_persian_digits(str(text))


def _fa_num(value: float, digits: int = 2) -> str:
    return _fa(f"{value:.{digits}f}").replace(".", "٫")


def grade_color(g: float | None) -> str:
    if g is None or g <= 0:
        return theme.TEXT_DIM
    for threshold, color in GRADE_COLORS:
        if g >= threshold:
            return color
    return theme.RED


class CourseDialog(QDialog):
    def __init__(self, parent, course: models.Course | None = None):
        super().__init__(parent)
        self._course = course
        self.setWindowTitle("ویرایش درس" if course else "افزودن درس")
        self.setMinimumWidth(380)
        self.result_course: models.Course | None = None

        form = QFormLayout(self)
        self.name_input = QComboBox()
        self.name_input.setEditable(True)
        self.name_input.lineEdit().setText(course.name if course else "")
        self.name_input.lineEdit().setPlaceholderText("نام درس")
        form.addRow("نام درس:", self.name_input)

        self.credits_input = QSpinBox()
        self.credits_input.setRange(1, 6)
        self.credits_input.setValue(course.credits if course else 3)
        form.addRow("واحد:", self.credits_input)

        self.grade_input = QDoubleSpinBox()
        self.grade_input.setRange(0, 20)
        self.grade_input.setDecimals(2)
        self.grade_input.setSingleStep(0.25)
        self.grade_input.setValue(course.grade if course and course.grade else 0)
        self.grade_input.setToolTip(
            "نمره ۰ = هنوز ثبت نشده • کمتر از ۱۰ = مردود • ۱۰ به بالا = قبول")
        form.addRow("نمره (۰ = ثبت نشده):", self.grade_input)

        self.planned_input = QComboBox()
        self.planned_input.addItems(["درس گذرانده / جاری", "درس برنامه‌ریزی‌شده (ترم آینده)"])
        if course and course.is_planned:
            self.planned_input.setCurrentIndex(1)
        form.addRow("وضعیت:", self.planned_input)

        form.addRow(dialog_buttons(self, "ذخیره", "انصراف"))

    def accept(self):
        name = self.name_input.currentText().strip()
        if not name:
            QMessageBox.warning(self, "خطا", "نام درس خالی است.")
            self.name_input.setFocus()
            return
        grade = round(float(self.grade_input.value()), 2)
        planned = self.planned_input.currentIndex() == 1
        if planned and grade > 0:
            QMessageBox.warning(
                self, "وضعیت نامعتبر",
                "درس برنامه‌ریزی‌شده (ترم آینده) نمی‌تواند نمره داشته باشد.\n"
                "یا نمره را ۰ بگذار یا وضعیت را «درس گذرانده / جاری» انتخاب کن.")
            self.grade_input.setFocus()
            return
        self.result_course = models.Course(
            name=name,
            credits=self.credits_input.value(),
            grade=grade if grade > 0 else None,
            is_planned=planned,
        )
        super().accept()


class UniversityPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        self.current_semester_index = -1
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(12)

        header = SectionHeader("🎓 مسیر تحصیلی دانشگاه",
                               "ترم‌ها، دروس و معدل — مطابق فرمت university_data.json")
        btn_add_sem = header.add_button("➕ ترم جدید")
        btn_add_sem.clicked.connect(self.add_semester)
        btn_import = header.add_button("📥 ایمپورت جیسون دانشگاه", "")
        btn_import.clicked.connect(self.import_university)
        btn_export = header.add_button("💾 خروجی جیسون", "")
        btn_export.clicked.connect(self.export_university)
        outer.addWidget(header)

        # KPI ردیف
        kpis = QHBoxLayout()
        self.kpi_gpa = KpiCard("معدل کل وزنی", "🎓", theme.GREEN)
        self.kpi_credits = KpiCard("واحد گذرانده", "📚", theme.BLUE)
        self.kpi_semesters = KpiCard("تعداد ترم", "🗓", "#e879f9")
        self.kpi_courses = KpiCard("کل دروس", "📝", theme.ORANGE)
        for k in (self.kpi_gpa, self.kpi_credits, self.kpi_semesters, self.kpi_courses):
            kpis.addWidget(k)
        outer.addLayout(kpis)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # لیست ترم‌ها
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.addWidget(QLabel("ترم‌ها"))
        self.semester_list = QListWidget()
        self.semester_list.currentRowChanged.connect(self.on_semester_selected)
        left_lay.addWidget(self.semester_list)
        btn_del_sem = QPushButton("🗑 حذف ترم")
        btn_del_sem.setObjectName("danger")
        btn_del_sem.clicked.connect(self.delete_semester)
        left_lay.addWidget(btn_del_sem)
        left.setFixedWidth(250)
        splitter.addWidget(left)

        # جدول دروس + نمودار
        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(10)

        self.semester_title = QLabel("دروس ترم")
        self.semester_title.setObjectName("h2")
        right_lay.addWidget(self.semester_title)

        self.courses_table = QTableWidget()
        self.courses_table.setColumnCount(4)
        self.courses_table.setHorizontalHeaderLabels(["درس", "واحد", "نمره", "وضعیت"])
        self.courses_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.courses_table.verticalHeader().setVisible(False)
        self.courses_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.courses_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.courses_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.courses_table.setAlternatingRowColors(True)
        self.courses_table.doubleClicked.connect(self.edit_course)
        right_lay.addWidget(self.courses_table)

        btn_row = QHBoxLayout()
        btn_add_course = QPushButton("➕ افزودن درس")
        btn_add_course.setObjectName("primary")
        btn_add_course.clicked.connect(self.add_course)
        btn_edit_course = QPushButton("✏️ ویرایش درس")
        btn_edit_course.clicked.connect(self.edit_course)
        btn_del_course = QPushButton("🗑 حذف درس")
        btn_del_course.setObjectName("danger")
        btn_del_course.clicked.connect(self.delete_course)
        btn_row.addWidget(btn_add_course)
        btn_row.addWidget(btn_edit_course)
        btn_row.addWidget(btn_del_course)
        btn_row.addStretch()
        self.semester_gpa_label = QLabel()
        self.semester_gpa_label.setObjectName("accent")
        btn_row.addWidget(self.semester_gpa_label)
        right_lay.addLayout(btn_row)

        chart_card, chart_lay = make_card()
        self.gpa_chart = charts.make_canvas(5.5, 2.4)
        chart_lay.addWidget(self.gpa_chart)
        right_lay.addWidget(chart_card)

        splitter.addWidget(right)
        splitter.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        splitter.setSizes([280, 900])
        outer.addWidget(splitter, 1)

    # ------------------------------------------------------------ رفرش

    def refresh(self):
        uni = self.store.university
        gpa = uni.overall_gpa()
        self.kpi_gpa.set_value(_fa_num(gpa) if gpa else "—")
        self.kpi_credits.set_value(_fa(uni.total_passed_credits()))
        self.kpi_semesters.set_value(_fa(len(uni.semesters)))
        self.kpi_courses.set_value(_fa(sum(len(s.courses) for s in uni.semesters)))

        self.semester_list.blockSignals(True)
        self.semester_list.clear()
        for s in uni.semesters:
            sgpa = s.gpa()
            gpa_text = _fa_num(sgpa) if sgpa else "در حال گذراندن"
            self.semester_list.addItem(
                f"{s.name}  ({gpa_text} • {_fa(s.total_credits())} واحد)")
        # انتخاب ترم قبلی یا اولین ترم
        if uni.semesters:
            row = self.current_semester_index if \
                0 <= self.current_semester_index < len(uni.semesters) else 0
            self.semester_list.setCurrentRow(row)
            self.current_semester_index = row
        else:
            self.current_semester_index = -1
        self.semester_list.blockSignals(False)

        # فقط ترم‌های نمره‌دار در روند معدل
        graded = [(s.name, round(s.gpa(), 2)) for s in uni.semesters if s.gpa() > 0]
        charts.gpa_trend(
            self.gpa_chart,
            [name for name, _ in graded],
            [g for _, g in graded],
        )
        self.refresh_courses()

    def refresh_courses(self):
        uni = self.store.university
        if not (0 <= self.current_semester_index < len(uni.semesters)):
            self.courses_table.setRowCount(0)
            self.semester_title.setText("دروس ترم")
            self.semester_gpa_label.setText("معدل ترم: —")
            return
        sem = uni.semesters[self.current_semester_index]
        self.semester_title.setText(
            f"دروس {sem.name} — سال {_fa(sem.year)} (میلادی)")
        self.courses_table.setRowCount(len(sem.courses))
        for r, c in enumerate(sem.courses):
            item_name = QTableWidgetItem(c.name + (" ⏳" if c.is_planned else ""))
            item_credits = QTableWidgetItem(_fa(c.credits))
            if c.has_grade:
                grade_text = _fa_num(c.grade or 0)
            else:
                grade_text = "—"
            item_grade = QTableWidgetItem(grade_text)
            item_grade.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_credits.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            status = c.status_label
            item_status = QTableWidgetItem(status)
            item_status.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.courses_table.setItem(r, 0, item_name)
            self.courses_table.setItem(r, 1, item_credits)
            self.courses_table.setItem(r, 2, item_grade)
            self.courses_table.setItem(r, 3, item_status)
            item_grade.setForeground(QColor(grade_color(c.grade)))
            if c.is_passed:
                item_status.setForeground(QColor(theme.GREEN))
            elif c.is_failed:
                item_status.setForeground(QColor(theme.RED))
            elif c.is_planned:
                item_status.setForeground(QColor(theme.BLUE))
            else:
                item_status.setForeground(QColor(theme.TEXT_DIM))
        gpa = sem.gpa()
        self.semester_gpa_label.setText(
            f"معدل ترم: {_fa_num(gpa)}" if gpa else "معدل ترم: —")
        self.semester_gpa_label.setToolTip(
            f"{_fa(sem.passed_credits())} واحد از {_fa(sem.total_credits())} واحد گذرانده")

    # ------------------------------------------------------------ اکشن‌ها

    def on_semester_selected(self, row):
        self.current_semester_index = row
        self.refresh_courses()

    def add_semester(self):
        name, ok = QInputDialog.getText(self, "ترم جدید", "نام ترم (مثال: ترم ۴):")
        name = (name or "").strip()
        if not ok or not name:
            return
        if any(s.name == name for s in self.store.university.semesters):
            self.window.toast.show_message("ترمی با این نام از قبل وجود دارد", success=False)
            return
        sems = self.store.university.semesters
        default_year = (sems[-1].year + 1) if sems and sems[-1].year else _dt.date.today().year
        year, ok2 = QInputDialog.getInt(self, "سال تحصیلی", "سال (میلادی):",
                                        default_year, 1300, 2200)
        if not ok2:
            return
        self.store.university.semesters.append(models.Semester(name=name, year=year))
        self.current_semester_index = len(self.store.university.semesters) - 1
        self.store.save()
        self.refresh()
        self.window.refresh_dashboard()
        self.window.toast.show_message(f"ترم «{name}» اضافه شد 🎓")

    def delete_semester(self):
        row = self.semester_list.currentRow()
        if row < 0:
            return
        sem = self.store.university.semesters[row]
        extra = f" و {_fa(len(sem.courses))} درس داخلش" if sem.courses else ""
        if QMessageBox.question(
                self, "حذف ترم",
                f"ترم «{sem.name}»{extra} حذف شود؟") == QMessageBox.StandardButton.Yes:
            del self.store.university.semesters[row]
            self.current_semester_index = -1
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("ترم حذف شد", success=False)

    def _current_semester(self) -> models.Semester | None:
        if 0 <= self.current_semester_index < len(self.store.university.semesters):
            return self.store.university.semesters[self.current_semester_index]
        return None

    def add_course(self):
        sem = self._current_semester()
        if not sem:
            QMessageBox.information(self, "ترم انتخاب نشده", "اول یک ترم انتخاب کن.")
            return
        dlg = CourseDialog(self)
        if dlg.exec() and dlg.result_course:
            course = dlg.result_course
            course.semester = sem.name
            sem.courses.append(course)
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("درس اضافه شد 📚")

    def edit_course(self, *_args):
        sem = self._current_semester()
        row = self.courses_table.currentRow()
        if not sem or row < 0 or row >= len(sem.courses):
            if not sem:
                return
            self.window.toast.show_message("اول یک درس از جدول انتخاب کن", success=False)
            return
        dlg = CourseDialog(self, course=sem.courses[row])
        if dlg.exec() and dlg.result_course:
            new = dlg.result_course
            new.semester = sem.name
            sem.courses[row] = new
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("درس به‌روزرسانی شد ✏️")

    def delete_course(self):
        sem = self._current_semester()
        row = self.courses_table.currentRow()
        if not sem or row < 0 or row >= len(sem.courses):
            return
        course = sem.courses[row]
        if QMessageBox.question(
                self, "حذف درس",
                f"درس «{course.name}» حذف شود؟") == QMessageBox.StandardButton.Yes:
            del sem.courses[row]
            self.store.save()
            self.refresh()
            self.window.refresh_dashboard()
            self.window.toast.show_message("درس حذف شد", success=False)

    def import_university(self):
        path, _ = QFileDialog.getOpenFileName(self, "انتخاب جیسون دانشگاه", "", "JSON (*.json)")
        if not path:
            return
        try:
            result = self.store.import_university_file(path)
        except Exception as e:
            QMessageBox.critical(self, "خطای ایمپورت", str(e))
            return
        self.store.save()
        self.current_semester_index = 0
        self.window.reload_all()
        self.window.toast.show_message(
            f"{_fa(result['detail'])} ایمپورت شد ✅")

    def export_university(self):
        path, _ = QFileDialog.getSaveFileName(self, "خروجی دانشگاه", "university_data.json",
                                              "JSON (*.json)")
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            self.store.export_university(path)
            self.window.toast.show_message("خروجی دانشگاه ذخیره شد ✅")
        except Exception as e:
            QMessageBox.critical(self, "خطا", f"ذخیره خروجی ناموفق بود:\n{e}")
