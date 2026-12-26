"""صفحه تنظیمات — پومودورو، داده و بکاپ، درباره."""
from __future__ import annotations

import os
import shutil

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QFileDialog, QFormLayout, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QSpinBox, QVBoxLayout, QWidget, QListWidget,
)

from ..core import jalali
from . import theme
from .widgets import SectionHeader, make_card


def _open_path(path: str):
    """بازکردن فایل/پوشه با برنامه پیش‌فرض سیستم (کراس‌پلتفرم)."""
    QDesktopServices.openUrl(QUrl.fromLocalFile(path))


class SettingsPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(14)
        outer.addWidget(SectionHeader("⚙️ تنظیمات", "پیکربندی، داده‌ها و پشتیبان‌گیری"))

        columns = QHBoxLayout()
        columns.setSpacing(14)

        # ---------------- پومودورو
        pomo_card, pomo_lay = make_card()
        pomo_lay.addWidget(QLabel("⏱ پومودورو و هدف روزانه"))
        form = QFormLayout()
        self.work_spin = QSpinBox()
        self.work_spin.setRange(5, 90)
        self.work_spin.setSuffix(" دقیقه")
        form.addRow("مدت کار:", self.work_spin)
        self.break_spin = QSpinBox()
        self.break_spin.setRange(1, 30)
        self.break_spin.setSuffix(" دقیقه")
        form.addRow("مدت استراحت:", self.break_spin)
        self.goal_spin = QSpinBox()
        self.goal_spin.setRange(15, 720)
        self.goal_spin.setSuffix(" دقیقه")
        form.addRow("هدف مطالعه روزانه:", self.goal_spin)
        pomo_lay.addLayout(form)
        save_btn = QPushButton("💾 ذخیره تنظیمات")
        save_btn.setObjectName("primary")
        save_btn.clicked.connect(self.save_settings)
        pomo_lay.addWidget(save_btn)
        pomo_lay.addStretch()
        columns.addWidget(pomo_card, 1)

        # ---------------- داده‌ها
        data_card, data_lay = make_card()
        data_lay.addWidget(QLabel("📦 داده‌ها و پشتیبان‌گیری"))
        btn_open_dir = QPushButton("📂 بازکردن پوشه داده")
        btn_open_dir.clicked.connect(self.open_data_dir)
        data_lay.addWidget(btn_open_dir)

        self.backup_list = QListWidget()
        self.backup_list.setMaximumHeight(140)
        data_lay.addWidget(QLabel("بکاپ‌های روزانه (۳۰ نسخه اخیر):"))
        data_lay.addWidget(self.backup_list)
        restore_row = QHBoxLayout()
        btn_restore = QPushButton("♻️ بازیابی نسخه انتخاب‌شده")
        btn_restore.clicked.connect(self.restore_backup)
        btn_refresh = QPushButton("🔄")
        btn_refresh.setObjectName("iconBtn")
        btn_refresh.setToolTip("بازخوانی فهرست بکاپ‌ها")
        btn_refresh.setFixedWidth(40)
        btn_refresh.clicked.connect(self.refresh_backups)
        restore_row.addWidget(btn_restore)
        restore_row.addWidget(btn_refresh)
        data_lay.addLayout(restore_row)

        btn_export_all = QPushButton("💾 خروجی کامل استور (JSON)")
        btn_export_all.clicked.connect(self.export_all)
        data_lay.addWidget(btn_export_all)

        report_row = QHBoxLayout()
        btn_html = QPushButton("📄 گزارش HTML")
        btn_html.setObjectName("primary")
        btn_html.clicked.connect(self.export_html)
        btn_csv = QPushButton("📊 خروجی CSV")
        btn_csv.clicked.connect(self.export_csv)
        report_row.addWidget(btn_html)
        report_row.addWidget(btn_csv)
        data_lay.addLayout(report_row)

        data_lay.addWidget(QLabel("⚠️ ریست کل داده‌ها (غیرقابل بازگشت):"))
        btn_reset = QPushButton("💣 ریست کامل")
        btn_reset.setObjectName("danger")
        btn_reset.clicked.connect(self.reset_all)
        data_lay.addWidget(btn_reset)
        data_lay.addStretch()
        columns.addWidget(data_card, 1)

        outer.addLayout(columns)

        about_card, about_lay = make_card()
        about_lay.addWidget(QLabel("درباره"))
        about = QLabel(
            f"<b>پلنر حرفه‌ای</b> — برنامه‌ریز رودمپ، تحصیل و اهداف<br>"
            f"<span style='color:{theme.TEXT_DIM}'>"
            f"PyQt6 • استور مرکزی JSON • تقویم شمسی • پومودورو • گزارش HTML/CSV<br>"
            f"مسیر داده: {self.store.path}</span>")
        about.setTextFormat(Qt.TextFormat.RichText)
        about.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        about.setWordWrap(True)
        about_lay.addWidget(about)
        outer.addWidget(about_card)
        outer.addStretch()

        self.refresh()

    # ------------------------------------------------------------ رفرش

    def refresh(self):
        """بارگذاری دوباره مقادیر از استور (بعد از بازیابی/ریست/ایمپورت)."""
        def _int_setting(key: str, default: int) -> int:
            try:
                return int(self.store.settings.get(key, default))
            except (TypeError, ValueError):
                return default

        for spin, key, default in ((self.work_spin, "pomodoro_work", 25),
                                   (self.break_spin, "pomodoro_break", 5),
                                   (self.goal_spin, "daily_goal_minutes", 120)):
            spin.blockSignals(True)
            spin.setValue(max(spin.minimum(), min(spin.maximum(), _int_setting(key, default))))
            spin.blockSignals(False)
        self.refresh_backups()

    def refresh_backups(self):
        self.backup_list.clear()
        backups = self.store.list_backups()
        for name in backups:
            # نام خوانا: planner_store_20261223.json → ۱۴۰۵/۱۰/۰۲ (20261223)
            label = name
            stem = os.path.splitext(name)[0]
            stamp = stem.replace("planner_store_", "")
            if len(stamp) == 8 and stamp.isdigit():
                try:
                    import datetime as _dt
                    d = _dt.date(int(stamp[:4]), int(stamp[4:6]), int(stamp[6:8]))
                    label = f"{jalali.format_jalali(d, with_weekday=True)} — {name}"
                except ValueError:
                    pass
            self.backup_list.addItem(label)
        if not backups:
            self.backup_list.addItem("هنوز بکاپی ساخته نشده است")

    def _selected_backup(self) -> str | None:
        row = self.backup_list.currentRow()
        if row < 0:
            return None
        item = self.backup_list.item(row)
        text = item.text()
        if " — " in text and text.split(" — ")[-1].startswith("planner_store_"):
            return text.split(" — ")[-1]
        if text.startswith("planner_store_"):
            return text
        return None

    # ------------------------------------------------------------ اکشن‌ها

    def save_settings(self):
        s = self.store.settings
        s["pomodoro_work"] = self.work_spin.value()
        s["pomodoro_break"] = self.break_spin.value()
        s["daily_goal_minutes"] = self.goal_spin.value()
        self.store.save()
        if hasattr(self.window, "pomodoro"):
            self.window.pomodoro.apply_settings()
        self.refresh_backups()
        self.window.toast.show_message(
            f"تنظیمات ذخیره شد ✅ — کار {jalali.to_persian_digits(self.work_spin.value())} دقیقه، "
            f"استراحت {jalali.to_persian_digits(self.break_spin.value())} دقیقه")

    def open_data_dir(self):
        os.makedirs(self.store.data_dir, exist_ok=True)
        if not _open_path(self.store.data_dir):
            QMessageBox.information(self, "پوشه داده", self.store.data_dir)

    def restore_backup(self):
        name = self._selected_backup()
        if not name:
            self.window.toast.show_message("اول یک بکاپ از فهرست انتخاب کن", success=False)
            return
        if QMessageBox.question(
                self, "بازیابی",
                f"استور از «{name}» بازیابی شود؟ تغییرات فعلی از دست می‌رود.") == \
                QMessageBox.StandardButton.Yes:
            try:
                self.store.restore_backup(name)
                self.window.reload_all()
                self.window.toast.show_message("بازیابی انجام شد ✅")
            except Exception as e:
                QMessageBox.critical(self, "خطا", f"بازیابی ناموفق بود:\n{e}")

    def export_all(self):
        path, _ = QFileDialog.getSaveFileName(self, "خروجی کامل", "planner_store_export.json",
                                              "JSON (*.json)")
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            self.store.save()
            if os.path.abspath(path) != os.path.abspath(self.store.path):
                shutil.copyfile(self.store.path, path)
            self.window.toast.show_message("استور کامل ذخیره شد ✅")
        except Exception as e:
            QMessageBox.critical(self, "خطا", f"ذخیره خروجی ناموفق بود:\n{e}")

    def export_html(self):
        from ..features import reports
        path, _ = QFileDialog.getSaveFileName(self, "گزارش HTML", "planner_report.html",
                                              "HTML (*.html)")
        if not path:
            return
        if not path.lower().endswith(".html"):
            path += ".html"
        try:
            reports.export_html_report(self.store, path)
        except Exception as e:
            QMessageBox.critical(self, "خطا", f"ساخت گزارش ناموفق بود:\n{e}")
            return
        self.window.toast.show_message("گزارش HTML ساخته شد ✅")
        _open_path(path)

    def export_csv(self):
        from ..features import reports
        base, _ = QFileDialog.getSaveFileName(self, "خروجی CSV", "planner_tasks.csv",
                                              "CSV (*.csv)")
        if not base:
            return
        root, ext = os.path.splitext(base)
        ext = ext or ".csv"
        try:
            reports.export_tasks_csv(self.store, base)
            reports.export_university_csv(self.store, root + "_university" + ext)
        except Exception as e:
            QMessageBox.critical(self, "خطا", f"ذخیره CSV ناموفق بود:\n{e}")
            return
        self.window.toast.show_message("دو فایل CSV ذخیره شد (تسک‌ها + دانشگاه) ✅")

    def reset_all(self):
        if QMessageBox.warning(
                self, "ریست کامل",
                "همه رودمپ‌ها، دروس، اهداف، ماموریت‌ها، ددلاین‌ها، مطالعه و برنامه‌های روزانه "
                "پاک می‌شوند. مطمئنی؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == \
                QMessageBox.StandardButton.Yes:
            self.store.reset_all()
            self.store.save()
            self.window.reload_all()
            self.window.toast.show_message("همه داده‌ها پاک شد", success=False)
