"""نقطه اجرای پلنر حرفه‌ای.

اجرا:  python -m pro_planner.main
یا:    python pro_planner/main.py   (از ریشه پروژه)
"""
from __future__ import annotations

import os
import shutil
import sys

# اجرای مستقیم فایل: مسیر ریشه را اضافه کن
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from pro_planner.core.store import Store
    from pro_planner.ui import theme
    from pro_planner.ui.theme import stylesheet
    from pro_planner.ui.main_window import MainWindow
else:
    from .core.store import Store
    from .ui import theme
    from .ui.theme import stylesheet
    from .ui.main_window import MainWindow


def _resource_dir() -> str:
    """ریشه فایل‌های همراه برنامه (dev: کنار main.py، frozen: پوشه PyInstaller)."""
    return getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))


def _frozen_data_dir() -> str:
    """پوشه داده پایدار اپ نصب‌شده در Application Support (با کپی داده اولیه)."""
    data_dir = os.path.join(
        os.path.expanduser("~"), "Library", "Application Support", "PlannerProfessional")
    os.makedirs(data_dir, exist_ok=True)
    if not os.path.exists(os.path.join(data_dir, "planner_store.json")):
        seed = os.path.join(_resource_dir(), "bundle_data")
        if os.path.isdir(seed):
            shutil.copytree(seed, data_dir, dirs_exist_ok=True)
    return data_dir


# فونت فارسی: Vazirmatn اگر کنار برنامه باشد
FONT_DIR = os.path.join(_resource_dir(), "assets")


def _load_fonts():
    try:
        from PyQt6.QtGui import QFontDatabase
        if os.path.isdir(FONT_DIR):
            for fname in sorted(os.listdir(FONT_DIR)):
                if fname.lower().endswith((".ttf", ".otf")):
                    QFontDatabase.addApplicationFont(os.path.join(FONT_DIR, fname))
    except Exception:
        pass


def _first_run_import(store: Store, project_root: str) -> list[str]:
    """فقط در اولین اجرا (وقتی هنوز فایل داده ساخته نشده)، جیسون‌های معروف
    کنار پروژه را در صورت وجود ایمپورت می‌کند.

    بعد از اولین اجرا — حتی اگر کاربر همه داده‌ها را پاک کند — دیگر خودکار
    چیزی ایمپورت نمی‌شود تا حذف‌های کاربر برنگردند.
    """
    imported: list[str] = []
    if not store.first_run:
        return imported
    for fname, custom in (("ai_planner_data.json", None),
                          ("migration_planner_data.json", "مهاجرت آلمان"),
                          ("university_data.json", None)):
        path = os.path.join(project_root, fname)
        if not os.path.exists(path):
            continue
        try:
            result = store.import_external_file(path, as_roadmap_name=custom or "")
            imported.append(str(result.get("detail", fname)))
        except Exception:
            continue
    if imported:
        store.save()
    return imported


def main():
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon
    from PyQt6.QtCore import Qt

    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("پلنر حرفه‌ای")
    app.setApplicationDisplayName("پلنر حرفه‌ای")
    icon_path = os.path.join(_resource_dir(), "assets", "icon.icns")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    _load_fonts()
    theme.setup_application(app)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setStyleSheet(stylesheet())

    # مسیر داده: در نسخه .app داخل Application Support، در حالت سورس کنار پکیج
    if getattr(sys, "frozen", False):
        project_root = _resource_dir()
        data_dir = _frozen_data_dir()
    else:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    store = Store(data_dir)

    imported = _first_run_import(store, project_root)
    if imported:
        print("ایمپورت اولیه:", "، ".join(imported))

    window = MainWindow(store, data_dir)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
