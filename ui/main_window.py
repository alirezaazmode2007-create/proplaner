"""پنجره اصلی اپ — ناوبری Sidebar + Stack صفحات + پومودورو + یادآور ددلاین."""
from __future__ import annotations

import datetime as _dt

from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QScrollArea, QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget,
)

from ..core import jalali
from ..features.pomodoro import PomodoroWidget
from . import theme
from .widgets import Toast
from .dashboard_page import DashboardPage
from .daily_plan_page import DailyPlanPage
from .monthly_plan_page import MonthlyPlanPage
from .roadmap_page import RoadmapPage
from .university_page import UniversityPage
from .goals_page import GoalsPage
from .deadlines_page import DeadlinesPage
from .study_page import StudyPage
from .settings_page import SettingsPage

NAV_ITEMS = [
    ("dashboard", "📊  داشبورد"),
    ("daily_plan", "📅  پلنر روزانه"),
    ("monthly_plan", "🗓  پلنر ماهانه"),
    ("deadlines", "⏰  ددلاین‌ها"),
    ("study", "📖  مطالعه"),
    ("roadmap", "🗺  نقشه‌های راه"),
    ("university", "🎓  مسیر تحصیلی"),
    ("goals", "🎯  اهداف و ماموریت"),
    ("settings", "⚙️  تنظیمات"),
]


class MainWindow(QMainWindow):
    def __init__(self, store, data_dir: str):
        # ترجمه فارسی دیالوگ‌های استاندارد + ارقام فارسی — باید پیش از ساخت
        # QMainWindow انجام شود تا ویجت‌های فرزند (مثل QSpinBox) locale فارسی بگیرند
        theme.setup_application(QApplication.instance())
        super().__init__()
        self.store = store
        self.data_dir = data_dir
        self._first_show_done = False
        self.setWindowTitle("پلنر حرفه‌ای — رودمپ، تحصیل و اهداف")
        self.resize(1480, 900)
        self.setMinimumSize(1120, 700)

        # اعمال تم ذخیره‌شده پیش از ساخت صفحات/ویجت‌ها
        canonical = theme.set_theme(self.store.settings.get("theme", theme.DEFAULT_THEME))
        self.store.settings["theme"] = canonical
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme.stylesheet())

        self.toast = Toast(self)
        self._pages: dict[str, QWidget] = {}
        self._nav_buttons: dict[str, QPushButton] = {}

        self._build_ui()
        self._setup_tray()
        self.reload_all()

        # یادآور ددلاین بعد از لود
        QTimer.singleShot(1200, self.check_deadline_alerts)

    # ------------------------------------------------------------ UI

    def _build_ui(self):
        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Sidebar (قابل اسکرول تا در ارتفاع‌های کم چیزی بریده نشود)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)
        side_outer = QVBoxLayout(sidebar)
        side_outer.setContentsMargins(0, 0, 0, 0)
        side_outer.setSpacing(0)

        side_scroll = QScrollArea()
        side_scroll.setWidgetResizable(True)
        side_scroll.setFrameShape(QFrame.Shape.NoFrame)
        side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        side_inner = QWidget()
        side_inner.setObjectName("sidebarInner")
        side_lay = QVBoxLayout(side_inner)
        side_lay.setContentsMargins(14, 18, 14, 12)
        side_lay.setSpacing(5)

        logo = QLabel("🧭 پلنر حرفه‌ای")
        logo.setObjectName("h2")
        side_lay.addWidget(logo)
        self.date_label = QLabel()
        self.date_label.setObjectName("dim")
        side_lay.addWidget(self.date_label)
        side_lay.addSpacing(10)

        for key, label in NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, k=key: self.navigate(k))
            side_lay.addWidget(btn)
            self._nav_buttons[key] = btn

        side_lay.addStretch()

        # پومودورو در پایین سایدبار
        self.pomodoro = PomodoroWidget(self)
        side_lay.addWidget(self.pomodoro)

        side_scroll.setWidget(side_inner)
        side_outer.addWidget(side_scroll)
        root.addWidget(sidebar)

        # ---- Stack صفحات
        self.stack = QStackedWidget()
        self._create_pages()
        root.addWidget(self.stack, 1)

        self.setCentralWidget(central)
        self.navigate("dashboard")

    def _create_pages(self):
        """ساخت/بازسازی همه صفحات با تم فعال فعلی."""
        self.dashboard_page = DashboardPage(self)
        self.daily_plan_page = DailyPlanPage(self)
        self.monthly_plan_page = MonthlyPlanPage(self)
        self.deadlines_page = DeadlinesPage(self)
        self.study_page = StudyPage(self)
        self.roadmap_page = RoadmapPage(self)
        self.university_page = UniversityPage(self)
        self.goals_page = GoalsPage(self)
        self.settings_page = SettingsPage(self)
        pages = (self.dashboard_page, self.daily_plan_page, self.monthly_plan_page,
                 self.deadlines_page, self.study_page, self.roadmap_page,
                 self.university_page, self.goals_page, self.settings_page)
        for page in pages:
            self.stack.addWidget(page)

        self._pages = {
            "dashboard": self.dashboard_page,
            "daily_plan": self.daily_plan_page,
            "monthly_plan": self.monthly_plan_page,
            "deadlines": self.deadlines_page,
            "study": self.study_page,
            "roadmap": self.roadmap_page,
            "university": self.university_page,
            "goals": self.goals_page,
            "settings": self.settings_page,
        }

    def _rebuild_pages(self):
        """تعویض تم: صفحات با رنگ‌های جدید بازسازی می‌شوند تا استایل‌های درون‌خطی هم به‌روز شوند."""
        current_key = "dashboard"
        current = self.stack.currentWidget()
        for key, page in self._pages.items():
            if page is current:
                current_key = key
                break
        for page in self._pages.values():
            if hasattr(page, "flush_pending"):
                page.flush_pending()
            self.stack.removeWidget(page)
            page.setParent(None)
            page.deleteLater()
        self._pages = {}
        self._create_pages()
        self.reload_all()
        self.navigate(current_key)

    def set_theme(self, name: str, *, from_settings: bool = False) -> str:
        """تغییر تم رنگی برنامه، ذخیره در استور و به‌روزرسانی کل رابط."""
        canonical = theme.set_theme(name)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme.stylesheet())
        self.store.settings["theme"] = canonical
        self.store.save()
        self.pomodoro.refresh_theme()
        self._refresh_tray_icon()
        if from_settings:
            # از داخل کلیک صفحه تنظیمات: بازسازی پس از پایان سیگنال تا صفحه فعلی امن حذف شود
            QTimer.singleShot(0, self._rebuild_pages)
        else:
            self._rebuild_pages()
        return canonical

    def navigate(self, key: str):
        for k, btn in self._nav_buttons.items():
            btn.setChecked(k == key)
        self.stack.setCurrentWidget(self._pages[key])
        page = self._pages[key]
        if hasattr(page, "refresh"):
            page.refresh()

    # ------------------------------------------------------------ رفرش سراسری

    def reload_all(self):
        """بعد از ایمپورت/بازیابی/ریست: همه صفحات از نو."""
        canonical = theme.resolve_theme(self.store.settings.get("theme", theme.DEFAULT_THEME))
        if canonical != theme.current_theme():
            # بازیابی بکاپ/ریست ممکن است تم ذخیره‌شده را عوض کرده باشد
            theme.set_theme(canonical)
            app = QApplication.instance()
            if app is not None:
                app.setStyleSheet(theme.stylesheet())
            self.pomodoro.refresh_theme()
            self._refresh_tray_icon()
            QTimer.singleShot(0, self._rebuild_pages)
            return
        for page in self._pages.values():
            if hasattr(page, "refresh"):
                page.refresh()
        self.pomodoro.apply_settings()
        self.pomodoro.reload_focus()
        self._update_date()

    def refresh_dashboard(self):
        self.dashboard_page.refresh()
        self._update_date()
        # پومودورو هم به رودمپ/تسک‌های جدید و آمار مطالعه امروز حساس است
        self.pomodoro.reload_focus()

    def _update_date(self):
        self.date_label.setText(jalali.format_jalali(_dt.date.today(), with_weekday=True))

    # ------------------------------------------------------------ System Tray و یادآور

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        self._refresh_tray_icon()
        self.tray.setToolTip("پلنر حرفه‌ای")
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _make_tray_icon(self) -> QIcon:
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(theme.ACCENT))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(2, 2, 60, 60, 16, 16)
        # عقربه قطب‌نما (شکل هندسی به‌جای ایموجی برای رندر مطمئن روی همه سیستم‌ها)
        painter.setPen(QPen(QColor("white"), 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(32, 32), 18, 18)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("white"))
        painter.drawPolygon(QPolygonF([
            QPointF(32, 16), QPointF(39, 32), QPointF(32, 48), QPointF(25, 32)]))
        painter.setBrush(QColor(theme.ACCENT))
        painter.drawPolygon(QPolygonF([
            QPointF(32, 22), QPointF(36, 32), QPointF(32, 42), QPointF(28, 32)]))
        painter.end()
        return QIcon(pixmap)

    def _refresh_tray_icon(self):
        if hasattr(self, "tray"):
            self.tray.setIcon(self._make_tray_icon())

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.showNormal()
            self.activateWindow()

    def check_deadline_alerts(self):
        """هشدار ددلاین‌های سررسید/امروز در شروع برنامه — همه منابع."""
        today_date = _dt.date.today()
        live = [d for d in self.store.all_deadlines()
                if not d["done"] and -3650 <= (d["date"] - today_date).days <= 0]
        overdue = [d for d in live if (d["date"] - today_date).days < 0]
        due_today = [d for d in live if (d["date"] - today_date).days == 0]
        if overdue or due_today:
            msg = []
            if overdue:
                msg.append(f"🔴 {len(overdue)} ددلاین گذشته")
            if due_today:
                msg.append(f"🟠 {len(due_today)} ددلاین امروز")
            self.tray.showMessage(
                "یادآور ددلاین — پلنر حرفه‌ای", " • ".join(msg) + " — داشبورد را ببین!",
                QSystemTrayIcon.MessageIcon.Warning, 6000)

    # ------------------------------------------------------------ رویدادها

    def showEvent(self, event):
        super().showEvent(event)
        if not self._first_show_done:
            self._first_show_done = True
            # بعد از اولین چیدمان (که عرض واقعی لیست‌ها مشخص می‌شود) ارتفاع آیتم‌ها را دقیق کن
            QTimer.singleShot(0, self._refresh_current_page)

    def _refresh_current_page(self):
        page = self.stack.currentWidget()
        if page is not None and hasattr(page, "refresh"):
            page.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Toast را وسط نگه دار
        if self.toast.isVisible():
            self.toast.move((self.width() - self.toast.width()) // 2, 24)

    def closeEvent(self, event):
        self.pomodoro.flush_on_close()
        self.store.save()
        super().closeEvent(event)
