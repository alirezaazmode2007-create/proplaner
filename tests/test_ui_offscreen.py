"""تست offscreen UI — کل اپ بدون نمایشگر بالا می‌آید و همه صفحات رفرش می‌شوند.

اجرا: QT_QPA_PLATFORM=offscreen python pro_planner/tests/test_ui_offscreen.py
"""
import datetime as _dt
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt, QCoreApplication, QEvent, QPoint  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QApplication, QCheckBox, QDialogButtonBox, QFrame, QHeaderView, QLabel,
    QLineEdit, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QTabWidget,
)

from pro_planner.core import jalali, models  # noqa: E402
from pro_planner.core.store import Store  # noqa: E402
from pro_planner.features import reports  # noqa: E402
from pro_planner.ui import charts, theme  # noqa: E402
from pro_planner.ui.theme import stylesheet  # noqa: E402
from pro_planner.ui.main_window import MainWindow  # noqa: E402
from pro_planner.ui.daily_plan_page import ActivityDialog, REVIEW_QUESTIONS  # noqa: E402
from pro_planner.ui.study_page import StudyLogDialog  # noqa: E402
from pro_planner.ui.goals_page import AchievementDialog, GoalDialog, MissionRow  # noqa: E402
from pro_planner.ui.deadlines_page import DeadlineDialog  # noqa: E402
from pro_planner.ui.roadmap_page import TaskDialog  # noqa: E402
from pro_planner.ui.university_page import CourseDialog  # noqa: E402
from pro_planner.ui.widgets import DeadlineBadge  # noqa: E402
from pro_planner.ui.monthly_plan_page import GRID_HEADER_H, MIN_ROW_H  # noqa: E402

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def flush(app):
    """پردازش رویدادها + حذف‌های تعویقی Qt (برای تست نبود ویجت شبح)."""
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def _button_labels(dialog):
    box = dialog.findChild(QDialogButtonBox)
    assert box is not None, type(dialog).__name__
    return (box.button(QDialogButtonBox.StandardButton.Ok).text(),
            box.button(QDialogButtonBox.StandardButton.Cancel).text())


def _no_ascii_digits(text: str) -> bool:
    return not any(ch.isascii() and ch.isdigit() for ch in text)


def test_dialogs_and_dates(app, window, store, today):
    """دیالوگ‌ها: تاریخ شمسی/میلادی، ساعت، حفظ فیلدها و ارقام فارسی اسپین‌باکس‌ها."""
    target = today - _dt.timedelta(days=10)
    day_fa = jalali.format_jalali(target)
    day_iso = target.isoformat()

    # --- ActivityDialog: ثبت با تاریخ شمسی و ساعت با ارقام فارسی
    dlg = ActivityDialog(window, target, store.roadmaps)
    assert _button_labels(dlg) == ("ذخیره", "انصراف")
    dlg.title_input.setText("تمرین تست رگرسیون")
    dlg.date_input.setText(day_fa)
    dlg.time_input.setText("۹:۵")
    dlg.duration_input.setValue(45)
    dlg.notes_input.setPlainText("یادداشت فعالیت")
    dlg.accept()
    act = dlg.result
    assert act is not None and act.date == target, act
    assert act.time == "09:05", act.time
    assert (act.duration_min, act.notes) == (45, "یادداشت فعالیت")

    # ویرایش: پیش‌پر شدن با ارقام فارسی و حفظ id؛ پذیرش تاریخ میلادی و ساعت لاتین
    edit = ActivityDialog(window, act.date, store.roadmaps, activity=act)
    assert edit.date_input.text() == day_fa and edit.time_input.text() == "۰۹:۰۵"
    edit.title_input.setText("تمرین تست ویرایش‌شده")
    edit.date_input.setText(day_iso)
    edit.time_input.setText("18:45")
    edit.accept()
    assert edit.result and edit.result.id == act.id and edit.result.date == target
    assert edit.result.time == "18:45" and edit.result.title == "تمرین تست ویرایش‌شده"
    store.add_planned(edit.result)
    store.save()

    # --- StudyLogDialog: تاریخ/ساعت، راهنمای تاریخ و حفظ اتصال مطالعه
    sd = StudyLogDialog(window)
    assert _button_labels(sd) == ("ذخیره", "انصراف")
    assert sd.date_input.text() == jalali.format_jalali(today)
    sd.date_input.setText(jalali.format_jalali(target))
    assert sd._date_hint.text() == "✓ " + jalali.format_jalali(target, with_weekday=True)
    sd.date_input.setText(jalali.format_jalali(today + _dt.timedelta(days=1)))
    assert "نمی‌تواند در آینده باشد" in sd._date_hint.text()
    sd.date_input.setText("تاریخ‌نامعتبر")
    assert "نامعتبر" in sd._date_hint.text()
    sd.date_input.setText(day_fa)
    sd.topic_input.setText("فصل تست مطالعه")
    sd.cat_input.setCurrentText("📚 درس")
    sd.hours_spin.setValue(1)
    sd.minutes_spin.setValue(30)
    sd.notes_input.setPlainText("نکته مطالعه")
    # ارقام فارسی اسپین‌باکس‌ها (locale فارسی تنظیم‌شده توسط theme.setup_application)
    assert _no_ascii_digits(sd.hours_spin.text()) and "۱" in sd.hours_spin.text()
    assert _no_ascii_digits(sd.minutes_spin.text()) and "۳۰" in sd.minutes_spin.text()
    sd.accept()
    log = sd.result
    assert log and log.minutes == 90 and log.date == target
    assert (log.topic, log.category, log.source, log.notes) == (
        "فصل تست مطالعه", "📚 درس", "manual", "نکته مطالعه")

    old_log = models.StudyLog(date=today - _dt.timedelta(days=1), minutes=50,
                              topic="مطالعه متصل", category="📚 درس", roadmap_id="rm-keep",
                              task_activity="تسک متصل", source="pomodoro", notes="قدیمی")
    sd2 = StudyLogDialog(window, old_log)
    assert sd2.date_input.text() == jalali.format_jalali(old_log.date)
    sd2.accept()
    r = sd2.result
    assert r is not None and r.id == old_log.id and r.minutes == 50
    assert (r.roadmap_id, r.task_activity, r.source) == ("rm-keep", "تسک متصل", "pomodoro")

    # --- GoalDialog: تاریخ هدف، پیشرفت و حفظ done/id در ویرایش
    gd = GoalDialog(window, store.roadmaps)
    assert _button_labels(gd) == ("ذخیره", "انصراف")
    gd.title_input.setText("هدف تست")
    gd.date_input.setText("۱۴۰۵/۱۲/۲۹")
    gd.progress_input.setValue(70)
    gd.category_input.setText("تحصیلی")
    gd.notes_input.setPlainText("یادداشت هدف")
    gd.accept()
    g = gd.result_goal
    assert g and g.target_date == jalali.parse_deadline("1405/12/29")
    assert g.progress_pct == 70 and g.category == "تحصیلی" and g.notes == "یادداشت هدف"
    assert gd.progress_value.text() == "۷۰٪"

    old_goal = models.Goal(title="هدف انجام‌شده", progress_pct=100, done=True)
    gd2 = GoalDialog(window, store.roadmaps, goal=old_goal)
    gd2.title_input.setText("هدف ویرایش‌شده")
    gd2.accept()
    assert gd2.result_goal and gd2.result_goal.id == old_goal.id
    assert gd2.result_goal.done is True and gd2.result_goal.progress_pct == 100

    # --- DeadlineDialog: تاریخ شمسی/میلادی، راهنما و حفظ منبع/نوع/وضعیت
    dd = DeadlineDialog(window)
    assert _button_labels(dd) == ("ذخیره", "انصراف")
    dd.title_input.setText("ددلاین تست")
    dd.date_input.setText("۱۴۰۵/۰۸/۲۰")
    assert dd._date_hint.text().startswith("✓ ")
    dd.date_input.setText("abc")
    assert "نامعتبر" in dd._date_hint.text()
    dd.date_input.setText("2026-11-05")
    dd.notes_input.setPlainText("یادداشت ددلاین")
    dd.accept()
    assert dd.result and dd.result.date == _dt.date(2026, 11, 5)
    assert (dd.result.kind, dd.result.source, dd.result.notes) == (
        "manual", models.SOURCE_MANUAL, "یادداشت ددلاین")

    old_dl = models.Deadline(title="ددلاین فایلی", date=today, source="my_file", kind="file",
                             category="🎓 تحصیلی", notes="n", done=True)
    dd2 = DeadlineDialog(window, old_dl)
    dd2.accept()
    assert dd2.result and dd2.result.id == old_dl.id
    assert (dd2.result.source, dd2.result.kind, dd2.result.done) == ("my_file", "file", True)

    # --- TaskDialog: وضعیت Done ↔ ۱۰۰٪، ددلاین شمسی و حفظ id/created_at/یادداشت
    phases = store.active_roadmap().phases
    assert phases
    td = TaskDialog(window, [p.name for p in phases], default_phase=phases[0].name)
    assert _button_labels(td) == ("ذخیره", "انصراف")
    td.activity_input.setText("تسک تست")
    td.status_input.setCurrentIndex(td.status_input.findData(models.STATUS_DONE))
    assert td.progress_input.value() == 100 and not td.progress_input.isEnabled()
    td.deadline_input.setText("۱۴۰۵/۰۸/۲۰")
    td.notes_input.setPlainText("یادداشت تسک")
    td.accept()
    t = td.result_task
    assert t and t.status == models.STATUS_DONE and t.progress_pct == 100
    assert t.deadline == jalali.parse_deadline("1405/08/20") == _dt.date(2026, 11, 11)
    assert t.phase == phases[0].name

    old_task = models.Task(activity="تسک قدیمی", phase=phases[0].name,
                           status=models.STATUS_IN_PROGRESS, progress_pct=35,
                           category="💻 پروژه", notes="یادداشت قبلی", created_at="2026-01-01")
    td2 = TaskDialog(window, [p.name for p in phases], task=old_task,
                     default_phase=phases[0].name)
    assert td2.progress_input.isEnabled() and td2.progress_input.value() == 35
    td2.accept()
    t2 = td2.result_task
    assert t2 and t2.id == old_task.id and t2.created_at == old_task.created_at
    assert (t2.notes, t2.category, t2.status, t2.progress_pct) == (
        "یادداشت قبلی", "💻 پروژه", models.STATUS_IN_PROGRESS, 35)

    # --- CourseDialog: نمره اعشاری فارسی، مردودی زیر ۱۰
    cd = CourseDialog(window)
    assert _button_labels(cd) == ("ذخیره", "انصراف")
    cd.name_input.setCurrentText("درس تست")
    cd.credits_input.setValue(3)
    cd.grade_input.setValue(9.5)
    assert "۹٫۵" in cd.grade_input.text() and _no_ascii_digits(cd.grade_input.text())
    cd.accept()
    c = cd.result_course
    assert c and (c.name, c.credits, c.grade) == ("درس تست", 3, 9.5)
    assert c.is_failed and not c.is_passed and c.has_grade

    # --- AchievementDialog: تاریخ شمسی، دسته و یادداشت
    ad = AchievementDialog(window)
    assert _button_labels(ad) == ("ذخیره", "انصراف")
    assert ad.date_input.text() == jalali.format_jalali(today)
    ad.title_input.setText("دستاورد تست")
    ad.category_input.setCurrentText("💻 فنی")
    ad.date_input.setText("۱۴۰۵/۰۸/۲۰")
    ad.notes_input.setPlainText("توضیح دستاورد")
    ad.accept()
    a = ad.result
    assert a and a.date == _dt.date(2026, 11, 11) and a.category == "💻 فنی"
    assert (a.title, a.notes) == ("دستاورد تست", "توضیح دستاورد")
    print("  dialogs/dates OK")


def test_daily_calendar_and_layout(app, window, store, today):
    """تقویم روزانه: فلش‌های ماه، ردیف‌های فعالیت با ساعت فارسی و ارتفاع درست."""
    target = today - _dt.timedelta(days=10)
    window.navigate("daily_plan")
    flush(app)
    dp = window.daily_plan_page
    prev_btn = next(b for b in dp.findChildren(QPushButton) if b.toolTip() == "ماه قبل")
    next_btn = next(b for b in dp.findChildren(QPushButton) if b.toolTip() == "ماه بعد")
    assert (prev_btn.text(), prev_btn.accessibleName()) == ("▶", "ماه قبل")
    assert (next_btn.text(), next_btn.accessibleName()) == ("◀", "ماه بعد")

    dp.select_day(today)
    flush(app)
    jy, jm, _ = jalali.date_to_jalali(today)
    expected_month = f"{jalali.PERSIAN_MONTHS[jm - 1]} {jalali.to_persian_digits(jy)}"
    assert dp.month_label.text() == expected_month
    prev_btn.click()
    flush(app)
    assert dp.month_label.text() != expected_month
    next_btn.click()
    flush(app)
    assert dp.month_label.text() == expected_month

    dp.select_day(target)
    flush(app)
    assert dp.day_title.text() == jalali.format_jalali(target, with_weekday=True)
    assert dp.day_list.count() == 1
    item = dp.day_list.item(0)
    row = dp.day_list.itemWidget(item)
    assert row is not None
    joined = " | ".join(lbl.text() for lbl in row.findChildren(QLabel))
    assert "تمرین تست ویرایش‌شده" in joined
    assert "⏰ " + jalali.to_persian_digits("18:45") in joined
    assert jalali.to_persian_digits(45) + " دقیقه" in joined
    assert "📝 یادداشت فعالیت" in joined
    assert abs(item.sizeHint().height() - row.height()) <= 1, (
        item.sizeHint().height(), row.height())
    assert item.sizeHint().height() >= row.minimumSizeHint().height()
    # آمار روز با ارقام فارسی
    assert _no_ascii_digits(dp.day_stats.text()) and "۱" in dp.day_stats.text(), dp.day_stats.text()

    # حداقل ابعاد پنجره، سایدبار ثابت و جهت RTL
    assert (window.minimumWidth(), window.minimumHeight()) == (1120, 700)
    window.resize(500, 400)
    flush(app)
    assert window.width() >= 1120 and window.height() >= 700
    window.resize(1120, 700)
    flush(app)
    sidebar = window.findChild(QFrame, "sidebar")
    assert sidebar is not None and sidebar.width() == 240
    assert app.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
    print("  daily/calendar/layout OK")


def test_daily_planner_redesign(app, window, store, today):
    """پلنر روزانه جدید: ساختار Daily Planner، تعامل/ذخیره روزانه، تقویم هم‌تم و تم‌پذیری."""
    import json

    window.resize(1480, 900)
    window.navigate("daily_plan")
    flush(app)
    dp = window.daily_plan_page
    dp.select_day(today)
    flush(app)

    # ---- ساختار برگه و کارت‌های طرح
    assert dp.sheet.objectName() == "dailySheet"
    assert dp.header.title_label.text() == "📅 پلنر روزانه"
    assert dp.header.sub_label.text() == "برنامه  •  تمرکز  •  دستاورد"
    assert dp.header.date_label.text() == jalali.format_jalali(today)
    assert "ماهانه" not in dp.header.title_label.text()
    assert dp.footer_label.text() == "فردای بهتر"
    assert len(dp.goal_fields) == models.DAILY_GOALS == 3
    assert [lbl.text() for lbl in dp.goal_num_labels] == ["۱", "۲", "۳"]
    assert [cb.text() for cb in dp.priority_checks] == ["زیاد", "متوسط", "کم"]
    assert len(dp.mood_buttons) == models.DAILY_MOOD_MAX == 5
    assert len(dp.water_buttons) == models.DAILY_WATER_MAX == 5
    assert len(dp.todo_checks) == len(dp.todo_fields) == models.DAILY_TODO_ROWS
    assert len(dp.schedule_fields) == len(dp.schedule_times) == models.DAILY_SCHEDULE_SLOTS == 17
    assert dp.schedule_times[0].text() == "۰۶:۰۰ –"
    assert dp.schedule_times[-1].text() == "۲۲:۰۰ –"
    assert all(_no_ascii_digits(lbl.text()) for lbl in dp.schedule_times)
    assert [cb.text() for cb in dp.review_checks] == REVIEW_QUESTIONS
    assert all(_no_ascii_digits(lbl.text()) for lbl in dp.goal_num_labels)

    # تقویم شمسی ۴۲ خانه‌ای هنوز سر جایش است و با تم روزانه استایل می‌گیرد
    assert len(dp.cells) == 42
    assert all(cell.day is not None and cell.objectName() == "dayCell" for cell in dp.cells)
    assert dp.calendar_card.objectName() == "calendarCard"
    pal = theme.daily_palette()
    selected_cell = next(c for c in dp.cells if c.day == today)
    assert pal["ACCENT"] in selected_cell.styleSheet()

    # ---- تعامل: اهداف، اولویت، حال‌وهوا، آب، کارها، زمان‌بندی، یادداشت، مرور
    assert dp.plan is not None and dp.plan.key() == today.isoformat()
    dp.goal_fields[0].setText("هدف اول تست")
    dp.goal_fields[1].setText("هدف دوم تست")
    dp.priority_checks[0].setChecked(True)
    QTest.mouseClick(dp.mood_buttons[2], Qt.MouseButton.LeftButton)
    QTest.mouseClick(dp.water_buttons[2], Qt.MouseButton.LeftButton)
    flush(app)
    assert dp.plan.goals[0] == "هدف اول تست" and dp.plan.goals[1] == "هدف دوم تست"
    assert dp.plan.priorities == [True, False, False]
    assert dp.plan.mood == 2
    assert dp.plan.water == 3 and dp.water_buttons[2].isChecked()
    # کلیک دوباره روی همان لیوان یکی کم می‌کند و کلیک بعدی برمی‌گرداند
    QTest.mouseClick(dp.water_buttons[2], Qt.MouseButton.LeftButton)
    flush(app)
    assert dp.plan.water == 2 and not dp.water_buttons[2].isChecked()
    QTest.mouseClick(dp.water_buttons[2], Qt.MouseButton.LeftButton)
    flush(app)
    assert dp.plan.water == 3

    dp.todo_fields[0].setText("کار اول امروز")
    dp.todo_checks[0].setChecked(True)
    dp.todo_fields[1].setText("کار دوم امروز")
    dp.schedule_fields[3].setText("جلسه تیم")
    dp.schedule_fields[-1].setText("مطالعه شب")
    dp.notes_edit.setPlainText("یادداشت امروز")
    dp.review_checks[1].setChecked(True)
    assert dp.plan.todos[0].text == "کار اول امروز" and dp.plan.todos[0].done is True
    assert dp.plan.todos[1].text == "کار دوم امروز" and dp.plan.todos[1].done is False
    assert dp.plan.schedule[3] == "جلسه تیم" and dp.plan.schedule[-1] == "مطالعه شب"
    assert dp.plan.notes == "یادداشت امروز"
    assert dp.plan.review == [False, True, False]

    # ذخیره روی دیسک و خواندن با استور تازه
    dp.flush_pending()
    with open(store.path, encoding="utf-8") as f:
        raw = json.load(f)
    saved = next(p for p in raw["daily_plans"] if p["date"] == today.isoformat())
    assert saved["goals"][0] == "هدف اول تست"
    assert saved["priorities"] == [True, False, False]
    assert (saved["mood"], saved["water"]) == (2, 3)
    assert saved["todos"][0] == {"text": "کار اول امروز", "done": True}
    assert saved["todos"][1] == {"text": "کار دوم امروز", "done": False}
    assert saved["schedule"][3] == "جلسه تیم" and saved["schedule"][-1] == "مطالعه شب"
    assert saved["notes"] == "یادداشت امروز" and saved["review"] == [False, True, False]
    loaded = Store(store.data_dir).daily_plan_for(today)
    assert loaded.goals[0] == "هدف اول تست" and loaded.mood == 2 and loaded.water == 3
    assert loaded.todos[0].done is True and loaded.schedule[3] == "جلسه تیم"
    assert loaded.notes == "یادداشت امروز" and loaded.review[1] is True

    # سوییچ روز: روز دیگر خالی است و برگشت داده‌ها را برمی‌گرداند
    other_day = today - _dt.timedelta(days=2)
    dp.select_day(other_day)
    flush(app)
    assert dp.plan.date == other_day and dp.goal_fields[0].text() == ""
    assert not dp.todo_checks[0].isChecked() and not dp.priority_checks[0].isChecked()
    assert dp.header.date_label.text() == jalali.format_jalali(other_day)
    dp.select_day(today)
    flush(app)
    assert dp.goal_fields[0].text() == "هدف اول تست"
    assert dp.goal_fields[1].text() == "هدف دوم تست"
    assert dp.priority_checks[0].isChecked() and dp.todo_checks[0].isChecked()
    assert dp.todo_fields[0].text() == "کار اول امروز"
    assert dp.schedule_fields[3].text() == "جلسه تیم"
    assert dp.notes_edit.toPlainText() == "یادداشت امروز"
    assert dp.review_checks[1].isChecked()
    assert dp.mood_buttons[2].isChecked() and dp.water_buttons[2].isChecked()

    # رفرش سراسری بدون از دست رفتن داده
    window.reload_all()
    flush(app)
    dp = window.daily_plan_page
    assert dp.goal_fields[0].text() == "هدف اول تست"
    assert dp.plan.mood == 2 and dp.plan.water == 3 and dp.todo_checks[0].isChecked()

    # ---- تم‌پذیری: تعویض تم صفحه را بازسازی می‌کند، داده می‌ماند و پالت روزانه عوض می‌شود
    dp.goal_fields[2].setText("هدف پیش از تعویض تم")
    dp.flush_pending()
    old_dp = dp
    window.set_theme("ocean")
    flush(app)
    dp2 = window.daily_plan_page
    pal2 = theme.daily_palette()
    assert theme.current_theme() == "ocean" and dp2 is not old_dp
    assert pal2["ACCENT"] == theme.THEMES["ocean"]["tokens"]["ACCENT"]
    assert pal2["ACCENT"] in dp2.sheet.styleSheet()
    assert pal2["BG"] in dp2.sheet.styleSheet()
    assert theme.rgba(pal2["BG_CARD"], 0.86) in dp2.sheet.styleSheet()
    assert dp2.goal_fields[0].text() == "هدف اول تست"
    assert dp2.goal_fields[2].text() == "هدف پیش از تعویض تم"
    assert dp2.mood_buttons[2].isChecked() and dp2.water_buttons[2].isChecked()
    assert dp2.todo_checks[0].isChecked() and dp2.notes_edit.toPlainText() == "یادداشت امروز"
    ocean_selected = next(c for c in dp2.cells if c.day == dp2.selected_day)
    assert pal2["ACCENT"] in ocean_selected.styleSheet()
    window.set_theme(theme.DEFAULT_THEME)
    flush(app)
    dp = window.daily_plan_page
    assert theme.current_theme() == theme.DEFAULT_THEME
    assert dp.goal_fields[0].text() == "هدف اول تست"

    # ---- چیدمان در دو عرض ۱۱۲۰×۷۰۰ و ۱۴۸۰×۹۰۰: بدون سرریز/بریدگی
    for w_px, h_px in ((1120, 700), (1480, 900)):
        window.resize(w_px, h_px)
        window.navigate("daily_plan")
        flush(app)
        dp = window.daily_plan_page
        assert window.width() == w_px and window.height() == h_px
        assert dp.minimumSizeHint().width() <= dp.width()
        assert dp.sheet.width() >= w_px - 265 and dp.sheet.height() >= h_px - 24
        assert dp.calendar_card.width() >= 280 and dp.day_card.width() >= 280
        assert dp.cells[0].width() >= 30 and dp.cells[0].height() >= 32
        for wid in (dp.sheet, dp.header.title_label, dp.header.date_label,
                    dp.calendar_card, dp.day_card, dp.goal_fields[0],
                    dp.priority_checks[0], dp.mood_buttons[0], dp.water_buttons[-1],
                    dp.todo_fields[0], dp.todo_fields[-1], dp.schedule_fields[0],
                    dp.schedule_fields[-1], dp.notes_edit, dp.review_checks[-1],
                    dp.footer_label, dp.btn_add):
            assert wid.isVisibleTo(dp), wid
            p = wid.mapTo(window, QPoint(0, 0))
            assert p.x() >= 0 and p.y() >= 0, (wid, p)
            assert p.x() + wid.width() <= window.width() + 1, (
                wid, p.x(), wid.width(), window.width())
            assert p.y() + wid.height() <= window.height() + 1, (
                wid, p.y(), wid.height(), window.height())
            assert wid.width() >= 10 and wid.height() >= 12, (
                wid, wid.width(), wid.height())
        # ردیف آخر زمان‌بندی و آخرین کار داخل کارت خودشان جا می‌شوند
        last_sched = dp.schedule_fields[-1].mapTo(dp.schedule_card, QPoint(0, 0))
        assert last_sched.y() + dp.schedule_fields[-1].height() <= dp.schedule_card.height() + 1
        last_todo = dp.todo_fields[-1].mapTo(dp.todo_card, QPoint(0, 0))
        assert last_todo.y() + dp.todo_fields[-1].height() <= dp.todo_card.height() + 1
        # هیچ فیلدی از عرض کارت بیرون نمی‌زند
        for field in (*dp.goal_fields, *dp.todo_fields, *dp.schedule_fields):
            p = field.mapTo(dp.sheet, QPoint(0, 0))
            assert p.x() >= 0 and p.x() + field.width() <= dp.sheet.width() + 1, (field, p)
        assert not dp.sheet.grab().isNull()
        assert not dp.calendar_card.grab().isNull()
        assert not dp.footer.grab().isNull()
    print("  daily planner redesign OK")


def test_monthly_planner(app, window, store, today):
    """پلنر ماهانه: تیتر جدید روزانه، ساختار برگه سبز، تعامل/ذخیره و چیدمان بدون سرریز."""
    import json

    # تیتر بخش برنامه روزانه فقط «پلنر روزانه» شد (بدون «و ماهانه»)
    window.navigate("daily_plan")
    flush(app)
    assert window.daily_plan_page.header.title_label.text() == "📅 پلنر روزانه"
    assert "ماهانه" not in window.daily_plan_page.header.title_label.text()

    # آیتم ناوبری و صفحه پلنر ماهانه
    window.resize(1120, 700)
    window.navigate("monthly_plan")
    flush(app)
    mp = window.monthly_plan_page
    assert window._pages["monthly_plan"] is mp
    assert "monthly_plan" in window._nav_buttons
    assert window._nav_buttons["monthly_plan"].isChecked()
    assert "پلنر روزانه" in window._nav_buttons["daily_plan"].text()
    assert "پلنر ماهانه" in window._nav_buttons["monthly_plan"].text()
    assert window.stack.currentWidget() is mp

    # ساختار برگه جدید مطابق طرح: بنر سرمه‌ای، جدول ۱۰×۳۱، ۱۰ اولویت، ۱۰ عادت، ۵ خط یادداشت
    assert not hasattr(mp, "header")
    assert mp.title_label.text() == "پلنر ماهانه"
    assert mp.banner_subtitle.text() == "برنامه‌ریزی، پیگیری و پیشرفت"
    assert mp.grid_header.title == "کارها و پیگیری روزانه"
    assert mp.priority_title_label.text() == "اولویت‌های ماه"
    assert mp.habits_title_label.text() == "عادت‌ساز ماهانه"
    assert (mp.grid.rows, mp.grid.cols) == (10, 31)
    assert len(mp.priority_fields) == 10 and len(mp.priority_num_labels) == 10
    assert [lbl.text() for lbl in mp.priority_num_labels] == [
        jalali.to_persian_digits(i + 1) for i in range(10)]
    assert len(mp.habit_checks) == 10 and len(mp.habit_edits) == 10
    assert all(isinstance(cb, QCheckBox) for cb in mp.habit_checks)
    assert len(mp.note_lines) == 5
    assert all(isinstance(f, QLineEdit) for f in mp.priority_fields + mp.note_lines)
    # عنوان پنل یادداشت‌ها از نظر بصری راست‌چین است (Qt در RTL پرچم را آینه می‌کند)
    assert mp.notes_title.text() == "یادداشت‌ها و ایده‌ها"
    assert mp.notes_title.alignment() & Qt.AlignmentFlag.AlignLeft
    # ستون عادت‌ها هم‌عرض ستون اولویت‌هاست (طرح دو ستونی متقارن)
    assert mp.habit_panel.width() == mp.priority_panel.width() == 224
    assert mp.habit_panel.width() == mp.priority_header.width()

    # ماه جاری + ارقام فارسی + ناوبری ماه
    jy, jm, _jd = jalali.date_to_jalali(today)
    expected_month = f"{jalali.PERSIAN_MONTHS[jm - 1]} {jalali.to_persian_digits(jy)}"
    assert mp.month_label.text() == expected_month
    assert mp.sheet_month_label.text() == expected_month
    assert _no_ascii_digits(mp.month_label.text())
    assert (mp.btn_prev.toolTip(), mp.btn_prev.text()) == ("ماه قبل", "▶")
    assert (mp.btn_next.toolTip(), mp.btn_next.text()) == ("ماه بعد", "◀")
    mp.btn_prev.click()
    flush(app)
    assert mp.month_label.text() != expected_month
    mp.btn_next.click()
    flush(app)
    assert mp.month_label.text() == expected_month
    mp.btn_prev.click()
    flush(app)
    mp.btn_today.click()
    flush(app)
    assert mp.month_label.text() == expected_month

    # چیدمان RTL: روز ۱ راست‌ترین ستون؛ اولویت‌ها راست جدول؛ عادت‌ها راست یادداشت‌ها
    grid_w = mp.grid.width()
    day1, day31 = mp.grid._cell_rect(0, 1), mp.grid._cell_rect(0, 31)
    assert abs(day1.right() - grid_w) <= 1.0 and abs(day31.left()) <= 1.0, (
        day1, day31, grid_w)
    assert day1.left() > day31.left()
    days = jalali.jalali_month_days(mp.view_jy, mp.view_jm)
    cw = grid_w / 31
    mid_y = mp.grid.height() // 2
    assert mp.grid._cell_at(QPoint(int(grid_w - 0.5 * cw), mid_y))[1] == 1
    assert mp.grid._cell_at(QPoint(int(grid_w - (days - 0.5) * cw), mid_y))[1] == days
    if days < 31:
        assert mp.grid._cell_at(QPoint(int(grid_w - (days + 0.5) * cw), mid_y)) is None
    sheet = mp.sheet
    p_prio = mp.priority_panel.mapTo(sheet, QPoint(0, 0))
    p_grid = mp.grid.mapTo(sheet, QPoint(0, 0))
    p_habit = mp.habit_panel.mapTo(sheet, QPoint(0, 0))
    p_notes = mp.notes_panel.mapTo(sheet, QPoint(0, 0))
    assert p_prio.x() >= p_grid.x() + mp.grid.width() - 1
    assert p_habit.x() >= p_notes.x() + mp.notes_panel.width() - 1
    assert abs(p_prio.y() - p_grid.y()) <= 1 and abs(p_habit.y() - p_notes.y()) <= 1

    # تعامل: اولویت‌ها، کلیک واقعی روی خانه جدول، عادت‌ها و یادداشت‌ها
    plan = mp.plan
    assert plan is not None and plan.key() == models.MonthlyPlan.key_for(jy, jm)
    mp.priority_fields[0].setText("پایان پروژه تست")
    mp.priority_fields[9].setText("اولویت دهم")
    assert plan.priorities[0] == "پایان پروژه تست" and plan.priorities[9] == "اولویت دهم"

    cell = mp.grid._cell_rect(0, 5)
    click_pos = cell.center().toPoint()
    QTest.mouseClick(mp.grid, Qt.MouseButton.LeftButton, pos=click_pos)
    flush(app)
    assert mp.plan.is_marked(0, 5), mp.plan.marks
    QTest.mouseClick(mp.grid, Qt.MouseButton.LeftButton, pos=click_pos)
    flush(app)
    assert not mp.plan.is_marked(0, 5)
    QTest.mouseClick(mp.grid, Qt.MouseButton.LeftButton, pos=click_pos)
    flush(app)
    assert mp.plan.is_marked(0, 5)

    days_in_month = jalali.jalali_month_days(mp.view_jy, mp.view_jm)
    if days_in_month < 31:
        before_marks = set(mp.plan.marks)
        mp._on_cell_clicked(0, 31)
        assert set(mp.plan.marks) == before_marks  # روز خارج از ماه علامت نمی‌خورد

    mp.habit_checks[0].setChecked(True)
    mp.habit_edits[0].setText("ورزش روزانه")
    assert mp.plan.habits[0].done is True and mp.plan.habits[0].label == "ورزش روزانه"
    mp.note_lines[0].setText("یادداشت خط اول")
    mp.note_lines[2].setText("یادداشت خط سوم")
    assert mp.plan.notes == "یادداشت خط اول\n\nیادداشت خط سوم"
    mp.flush_pending()

    # ذخیره روی دیسک (استور موقت تست) و بازیابی کامل
    with open(store.path, encoding="utf-8") as f:
        raw = json.load(f)
    saved_plan = next(p for p in raw["monthly_plans"]
                      if p["jy"] == mp.view_jy and p["jm"] == mp.view_jm)
    assert saved_plan["priorities"][0] == "پایان پروژه تست"
    assert saved_plan["notes"] == "یادداشت خط اول\n\nیادداشت خط سوم"
    assert "0:5" in saved_plan["marks"]
    assert saved_plan["habits"][0] == {"label": "ورزش روزانه", "done": True}
    loaded_store = Store(store.data_dir)
    loaded = loaded_store.monthly_plan_for(mp.view_jy, mp.view_jm)
    assert loaded.priorities[0] == "پایان پروژه تست" and loaded.is_marked(0, 5)
    assert loaded.habits[0].done is True and loaded.notes == "یادداشت خط اول\n\nیادداشت خط سوم"

    # سوییچ ماه: ماه جدید خالی است و برگشت به ماه قبل داده‌ها را برمی‌گرداند
    mp.btn_prev.click()
    flush(app)
    assert mp.plan.key() != plan.key()
    assert mp.priority_fields[0].text() == ""
    assert not mp.habit_checks[0].isChecked() and mp.note_lines[0].text() == ""
    mp.btn_next.click()
    flush(app)
    assert mp.priority_fields[0].text() == "پایان پروژه تست"
    assert mp.priority_fields[9].text() == "اولویت دهم"
    assert mp.habit_checks[0].isChecked() and mp.habit_edits[0].text() == "ورزش روزانه"
    assert mp.note_lines[0].text() == "یادداشت خط اول"
    assert mp.note_lines[2].text() == "یادداشت خط سوم"
    assert mp.plan.is_marked(0, 5)

    # رفرش/بازبارگذاری سراسری: نه ویجت تکراری، نه از دست رفتن داده
    n_edits = len(mp.findChildren(QLineEdit))
    window.reload_all()
    flush(app)
    assert len(mp.findChildren(QLineEdit)) == n_edits
    assert mp.priority_fields[0].text() == "پایان پروژه تست"
    assert mp.plan.is_marked(0, 5)

    # چیدمان در دو عرض ۱۱۲۰×۷۰۰ و ۱۴۸۰×۹۰۰: همه اجزا داخل پنجره و بدون سرریز/بریدگی
    for w_px, h_px, min_cell_w in ((1120, 700, 15), (1480, 900, 24)):
        window.resize(w_px, h_px)
        window.navigate("monthly_plan")
        flush(app)
        assert window.width() == w_px and window.height() == h_px
        assert mp.minimumSizeHint().width() <= mp.width()
        assert mp.sheet.width() >= 780 and mp.grid.height() >= 280
        assert mp.grid.width() / 31 >= min_cell_w
        assert mp.grid_header.width() == mp.grid.width()
        assert mp.priority_header.width() == mp.priority_panel.width()
        assert (mp.grid_header.mapTo(mp.middle_board, QPoint(0, 0)).x()
                == mp.grid.mapTo(mp.middle_board, QPoint(0, 0)).x())
        assert mp.priority_panel.width() >= 220
        for wid in (mp.sheet, mp.priority_panel, mp.grid, mp.habit_panel, mp.notes_panel,
                    mp.title_label, mp.priority_fields[0], mp.priority_fields[9],
                    mp.habit_checks[0], mp.habit_edits[9], mp.note_lines[0], mp.note_lines[4]):
            p = wid.mapTo(window, QPoint(0, 0))
            assert p.x() >= 0 and p.y() >= 0, (wid, p)
            assert p.x() + wid.width() <= window.width(), (
                wid, p.x(), wid.width(), window.width())
            assert p.y() + wid.height() <= window.height(), (
                wid, p.y(), wid.height(), window.height())
            assert wid.width() >= 12 and wid.height() >= 14, (
                wid, wid.width(), wid.height())
        # همه فیلدها کامل داخل پنل‌های خودشان جا می‌شوند
        for field in mp.priority_fields:
            p = field.mapTo(mp.priority_panel, QPoint(0, 0))
            assert p.x() >= 0 and p.x() + field.width() <= mp.priority_panel.width(), p
        for field in mp.note_lines:
            p = field.mapTo(mp.notes_panel, QPoint(0, 0))
            assert p.x() >= 0 and p.x() + field.width() <= mp.notes_panel.width(), p
        for field in (*mp.habit_edits, *mp.habit_checks):
            p = field.mapTo(mp.habit_panel, QPoint(0, 0))
            assert p.x() >= 0 and p.x() + field.width() <= mp.habit_panel.width(), p
        assert not mp.grid.grab().isNull()
        assert not mp.sheet.grab().isNull()
        if (w_px, h_px) == (1120, 700):
            # سایدبار با ۹ آیتم ناوبری + پومودورو باید کامل در ارتفاع کم جا شود (بدون اسکرول/بریدگی)
            side_scroll = window.findChild(QFrame, "sidebar").findChild(QScrollArea)
            assert side_scroll is not None
            assert side_scroll.verticalScrollBar().maximum() == 0, (
                side_scroll.widget().sizeHint().height(),
                side_scroll.viewport().height())

    # خروجی PDF برگه پلنر ماهانه
    with tempfile.TemporaryDirectory() as pdf_dir:
        pdf_path = mp.export_pdf(os.path.join(pdf_dir, "monthly"))
        assert pdf_path.endswith(".pdf") and os.path.exists(pdf_path)
        assert os.path.getsize(pdf_path) > 2000
        with open(pdf_path, "rb") as f:
            assert f.read(5) == b"%PDF-"
    print("  monthly planner OK")


def test_monthly_planner_add_rows(app, window, store, today):
    """افزودن/حذف موارد بیشتر از ۱۰ در «کارها و اولویت‌ها» با هم‌ترازی جدول و اسکرول."""
    import json

    window.resize(1120, 700)
    window.navigate("monthly_plan")
    flush(app)
    mp = window.monthly_plan_page
    assert len(mp.priority_fields) == 10 and mp.grid.rows == 10
    assert len(mp.priority_remove_btns) == 10 and all(b is None for b in mp.priority_remove_btns)
    assert mp.btn_add_priority.isEnabled()
    assert mp.btn_add_priority.text() == "+"
    assert mp.btn_add_priority.accessibleName() == "افزودن مورد جدید"
    assert "افزودن" in mp.btn_add_priority.toolTip()
    base_plan = mp.plan
    assert base_plan.key() == models.MonthlyPlan.key_for(mp.view_jy, mp.view_jm)
    base_priority0 = mp.priority_fields[0].text()
    base_priority9 = mp.priority_fields[9].text()
    base_note0 = mp.note_lines[0].text()

    # کلیک واقعی روی دکمه + → ردیف یازدهم در پنل و جدول
    QTest.mouseClick(mp.btn_add_priority, Qt.MouseButton.LeftButton)
    QTest.qWait(30)
    flush(app)
    assert mp.plan is base_plan and mp.plan.rows == 11
    assert len(mp.priority_fields) == 11 and len(mp.priority_rows) == 11
    assert mp.grid.rows == 11 and len(mp.priority_num_labels) == 11
    assert mp.priority_num_labels[10].text() == "۱۱"
    assert _no_ascii_digits(mp.priority_num_labels[10].text())
    assert mp.priority_remove_btns[:10] == [None] * 10
    assert mp.priority_remove_btns[10] is not None
    assert mp.priority_remove_btns[10].toolTip() == "حذف اولویت ۱۱"
    assert mp.priority_remove_btns[10].accessibleName() == "حذف اولویت ۱۱"
    assert mp.priority_fields[0].text() == base_priority0  # متن‌های قبلی حفظ شدند
    assert mp.priority_fields[9].text() == base_priority9
    assert mp.priority_fields[10].hasFocus()

    # ویرایش مورد جدید و علامت‌زدن روزش با کلیک واقعی روی خانه جدول
    mp.priority_fields[10].setText("اولویت یازدهم آزمایشی")
    flush(app)
    assert mp.plan.priorities[10] == "اولویت یازدهم آزمایشی"
    QTest.mouseClick(mp.grid, Qt.MouseButton.LeftButton,
                     pos=mp.grid._cell_rect(10, 4).center().toPoint())
    flush(app)
    assert mp.plan.is_marked(10, 4)

    # سه ردیف دیگر (مجموع ۱۴): اسکرول عمودی فعال و پنل/جدول داخل یک بوم هم‌تراز
    for _ in range(3):
        QTest.mouseClick(mp.btn_add_priority, Qt.MouseButton.LeftButton)
        QTest.qWait(25)
        flush(app)
    assert mp.plan.rows == 14 and mp.grid.rows == 14 and len(mp.priority_fields) == 14
    assert mp.priority_num_labels[13].text() == "۱۴"
    assert mp.priority_remove_btns[13] is not None
    assert mp.priority_remove_btns[13].toolTip() == "حذف اولویت ۱۴"
    min_inner = 14 * MIN_ROW_H
    assert mp.middle_inner.minimumHeight() == min_inner
    assert mp.middle_scroll.verticalScrollBar().maximum() > 0
    assert mp.middle_scroll.viewport().height() < min_inner
    assert mp.middle_inner.height() == mp.grid.height() == mp.priority_panel.height() == min_inner
    # سربرگ‌های ثابت (روزها + عنوان پنل و دکمه +) بیرون از اسکرول و هم‌عرض/هم‌تراز بدنه‌اند
    assert mp.grid_header.height() == mp.priority_header.height() == GRID_HEADER_H
    assert mp.grid_header.width() == mp.grid.width()
    assert mp.priority_header.width() == mp.priority_panel.width()
    assert (mp.grid_header.mapTo(mp.middle_board, QPoint(0, 0)).x()
            == mp.grid.mapTo(mp.middle_board, QPoint(0, 0)).x())
    assert (mp.priority_header.mapTo(mp.middle_board, QPoint(0, 0)).x()
            == mp.priority_panel.mapTo(mp.middle_board, QPoint(0, 0)).x())
    header_y = mp.grid_header.mapTo(mp.middle_board, QPoint(0, 0)).y()
    assert mp.priority_header.mapTo(mp.middle_board, QPoint(0, 0)).y() == header_y
    assert mp.btn_add_priority.isVisibleTo(mp)
    # جدول و پنل اولویت‌ها کنار هم داخل بوم اسکرول (پنل راست، جدول چپ)
    p_prio = mp.priority_panel.mapTo(mp.middle_inner, QPoint(0, 0))
    p_grid = mp.grid.mapTo(mp.middle_inner, QPoint(0, 0))
    assert p_prio.x() >= p_grid.x() + mp.grid.width() - 1
    assert p_prio.y() == p_grid.y() == 0
    assert p_prio.x() + mp.priority_panel.width() <= mp.middle_inner.width()
    # ردیف‌های پنل با ردیف‌های جدول هم‌ارتفاع‌اند (۱۰ ردیف پایه + ۴ ردیف اضافه)
    for r in (0, 9, 10, 13):
        grid_cy = mp.grid._cell_rect(r, 1).center().y()
        row_top = mp.priority_rows[r].mapTo(mp.middle_inner, QPoint(0, 0)).y()
        assert abs(grid_cy - (row_top + mp.priority_rows[r].height() / 2)) <= 3, (
            r, grid_cy, row_top, mp.priority_rows[r].height())
    # ردیف چهاردهم پس از کلیک + در دید قرار گرفته و فوکوس دارد
    vp = mp.middle_scroll.viewport()
    vis_top = mp.priority_rows[13].mapTo(vp, QPoint(0, 0)).y()
    assert 0 <= vis_top and vis_top + mp.priority_rows[13].height() <= vp.height() + 1, (
        vis_top, mp.priority_rows[13].height(), vp.height())
    assert mp.priority_fields[13].hasFocus()
    # با اسکرول تا انتها، سربرگ روزها و دکمه افزودن همچنان ثابت و در دید می‌مانند
    mp.middle_scroll.verticalScrollBar().setValue(mp.middle_scroll.verticalScrollBar().maximum())
    flush(app)
    assert mp.grid_header.mapTo(mp.middle_board, QPoint(0, 0)).y() == header_y
    assert mp.priority_header.mapTo(mp.middle_board, QPoint(0, 0)).y() == header_y
    assert mp.grid_header.isVisible() and mp.btn_add_priority.isVisible()
    assert mp.grid_header.width() == mp.grid.width()

    # متن و علامت ردیف‌های اضافه
    mp.priority_fields[11].setText("دوازدهم")
    mp.priority_fields[13].setText("چهاردهم")
    flush(app)
    QTest.mouseClick(mp.grid, Qt.MouseButton.LeftButton,
                     pos=mp.grid._cell_rect(13, 2).center().toPoint())
    flush(app)
    assert mp.plan.is_marked(13, 2) and mp.plan.is_marked(10, 4)
    # همه فیلدها/دکمه‌ها داخل عرض پنل جا می‌شوند
    for i in range(14):
        for wid in (mp.priority_fields[i], mp.priority_num_labels[i]):
            p = wid.mapTo(mp.priority_panel, QPoint(0, 0))
            assert p.x() >= 0 and p.x() + wid.width() <= mp.priority_panel.width(), (i, p)
        btn = mp.priority_remove_btns[i]
        if btn is not None:
            p = btn.mapTo(mp.priority_panel, QPoint(0, 0))
            assert p.x() >= 0 and p.x() + btn.width() <= mp.priority_panel.width(), (i, p)

    # ذخیره و بازیابی از دیسک با ۱۴ ردیف
    mp.flush_pending()
    with open(store.path, encoding="utf-8") as f:
        raw = json.load(f)
    saved = next(p for p in raw["monthly_plans"]
                 if p["jy"] == mp.view_jy and p["jm"] == mp.view_jm)
    assert len(saved["priorities"]) == 14
    assert saved["priorities"][10] == "اولویت یازدهم آزمایشی"
    assert saved["priorities"][11] == "دوازدهم" and saved["priorities"][13] == "چهاردهم"
    assert "10:4" in saved["marks"] and "13:2" in saved["marks"]
    loaded = Store(store.data_dir).monthly_plan_for(mp.view_jy, mp.view_jm)
    assert loaded.rows == 14 and loaded.is_marked(13, 2)

    # بازآوری سراسری: بدون ویجت تکراری/شبح و حفظ ۱۴ ردیف
    n_edits_before = len(mp.findChildren(QLineEdit))
    window.reload_all()
    flush(app)
    assert len(mp.priority_fields) == 14 and mp.grid.rows == 14
    assert mp.priority_rows_layout.count() == 14
    assert len(mp.priority_panel.findChildren(QLineEdit)) == 14
    assert len(mp.findChildren(QLineEdit)) == n_edits_before
    assert all(row.isVisibleTo(mp.priority_panel) for row in mp.priority_rows)
    assert mp.priority_fields[10].text() == "اولویت یازدهم آزمایشی"
    assert mp.priority_fields[11].text() == "دوازدهم"
    assert mp.priority_fields[13].text() == "چهاردهم"
    assert mp.plan.is_marked(10, 4) and mp.plan.is_marked(13, 2)

    # خروجی PDF با ۱۴ ردیف: همه ردیف‌ها رندر می‌شوند و وضعیت/اندازه برگه برمی‌گردد
    before_size = (mp.sheet.width(), mp.sheet.height())
    before_policy = mp.middle_scroll.verticalScrollBarPolicy()
    with tempfile.TemporaryDirectory() as pdf_dir:
        pdf_path = mp.export_pdf(os.path.join(pdf_dir, "monthly_extra"))
        assert os.path.getsize(pdf_path) > 3000
        with open(pdf_path, "rb") as f:
            assert f.read(5) == b"%PDF-"
    assert (mp.sheet.width(), mp.sheet.height()) == before_size
    assert mp.middle_scroll.verticalScrollBarPolicy() == before_policy
    assert mp.middle_inner.minimumHeight() == 14 * MIN_ROW_H
    assert mp.middle_scroll.verticalScrollBar().maximum() > 0

    # حذف ردیف خالی (ردیف ۱۲) با کلیک واقعی روی ✕ → بدون دیالوگ، ردیف چهاردهم به ۱۲ منتقل می‌شود
    QTest.mouseClick(mp.priority_remove_btns[12], Qt.MouseButton.LeftButton)
    QTest.qWait(30)
    flush(app)
    assert mp.plan.rows == 13 and mp.grid.rows == 13 and len(mp.priority_fields) == 13
    assert mp.priority_num_labels[12].text() == "۱۳"
    assert mp.priority_fields[11].text() == "دوازدهم"
    assert mp.priority_fields[12].text() == "چهاردهم"  # ردیف ۱۳ قبلی
    assert mp.plan.is_marked(12, 2) and not mp.plan.is_marked(13, 2)
    assert mp.plan.is_marked(10, 4)
    assert len(mp.priority_remove_btns) == 13 and mp.priority_remove_btns[12] is not None
    # حذف برنامه‌ای ردیف دارای داده/علامت (بدون دیالوگ) → ردیف‌های پایه دست‌نخورده
    assert mp.remove_priority(10) is True
    flush(app)
    assert mp.plan.rows == 12 and mp.grid.rows == 12
    assert not mp.plan.is_marked(10, 4)  # علامت ردیف حذف‌شده پاک شد
    assert mp.plan.is_marked(11, 2)  # ردیف چهاردهم یک پله بالا آمد
    assert mp.priority_fields[10].text() == "دوازدهم"
    assert mp.priority_fields[11].text() == "چهاردهم"
    assert mp.remove_priority(0) is False and mp.remove_priority(9) is False
    assert mp.plan.rows == 12

    # سوییچ ماه: ماه جدید ۱۰ ردیف پایه؛ برگشت، ۱۲ ردیف همین ماه برمی‌گردد
    mp.btn_prev.click()
    flush(app)
    assert len(mp.priority_fields) == 10 and mp.grid.rows == 10
    assert mp.btn_add_priority.isEnabled()
    assert mp.middle_inner.minimumHeight() == 10 * MIN_ROW_H
    assert mp.grid_header.width() == mp.grid.width()
    assert (mp.grid_header.mapTo(mp.middle_board, QPoint(0, 0)).x()
            == mp.grid.mapTo(mp.middle_board, QPoint(0, 0)).x())
    mp.btn_next.click()
    flush(app)
    assert len(mp.priority_fields) == 12 and mp.grid.rows == 12
    assert mp.priority_fields[10].text() == "دوازدهم"
    assert mp.priority_fields[11].text() == "چهاردهم"
    assert mp.plan.is_marked(11, 2)
    assert mp.priority_fields[0].text() == base_priority0
    assert mp.priority_fields[9].text() == base_priority9
    assert mp.note_lines[0].text() == base_note0

    # پاک‌سازی ردیف‌های اضافه → برگشت به ساختار پایه ۱۰ ردیفی و بدون اسکرول در ۱۱۲۰×۷۰۰
    assert mp.remove_priority(11) is True and mp.remove_priority(10) is True
    flush(app)
    assert mp.plan.rows == 10 and mp.grid.rows == 10 and len(mp.priority_fields) == 10
    assert mp.middle_inner.minimumHeight() == 10 * MIN_ROW_H
    assert mp.middle_scroll.verticalScrollBar().maximum() == 0
    assert mp.grid_header.width() == mp.grid.width()
    assert (mp.grid_header.mapTo(mp.middle_board, QPoint(0, 0)).x()
            == mp.grid.mapTo(mp.middle_board, QPoint(0, 0)).x())
    assert all(b is None for b in mp.priority_remove_btns)
    assert mp.btn_add_priority.isEnabled()
    assert mp.plan.is_marked(0, 5)  # داده‌های ردیف پایه دست‌نخورده
    mp.flush_pending()

    # سقف: با رسیدن به MONTHLY_MAX_ROWS دکمه افزودن غیرفعال و افزودن بیشتر رد می‌شود
    saved_priorities = list(mp.plan.priorities)
    saved_marks = set(mp.plan.marks)
    mp.plan.priorities = [""] * models.MONTHLY_MAX_ROWS
    mp._sync_priority_widgets()
    flush(app)
    assert len(mp.priority_fields) == models.MONTHLY_MAX_ROWS and mp.grid.rows == models.MONTHLY_MAX_ROWS
    assert not mp.btn_add_priority.isEnabled()
    assert mp.add_priority() is None
    assert mp.plan.rows == models.MONTHLY_MAX_ROWS
    assert mp.middle_inner.minimumHeight() == models.MONTHLY_MAX_ROWS * MIN_ROW_H
    # بازگردانی حالت عادی
    mp.plan.priorities = saved_priorities
    mp.plan.marks = saved_marks
    mp._sync_priority_widgets()
    flush(app)
    assert len(mp.priority_fields) == 10 and mp.grid.rows == 10
    assert mp.btn_add_priority.isEnabled()
    assert mp.plan.is_marked(0, 5)
    mp.flush_pending()
    print("  monthly planner extra rows OK")


def test_dashboard_layout_and_deadlines(app, window, store, today):
    """داشبورد: چیدمان KPI واکنش‌گرا، عدم سرریز افقی، ردیف‌ها و برچسب ددلاین."""
    for title, delta, done in (("ددلاین عقب‌افتاده تست", -3, False),
                               ("ددلاین امروز تست", 0, False),
                               ("ددلاین نزدیک تست", 5, False),
                               ("ددلاین انجام‌شده تست", 2, True)):
        store.deadlines.append(models.Deadline(
            title=title, date=today + _dt.timedelta(days=delta),
            source=models.SOURCE_MANUAL, kind="manual", category="📌 دیگر", done=done))
    long_mission = models.Mission(
        title="ماموریت طولانی تست — " + "بررسی دقیق جزئیات و شکستن خطوط در کارت باریک " * 2,
        repeat=models.REPEAT_DAILY)
    store.missions.append(long_mission)
    store.save()

    window.resize(1120, 700)
    window.navigate("dashboard")
    flush(app)
    d = window.dashboard_page

    # --- عرض کم ۱۱۲۰: KPI دو ردیف ۳تایی + بدون سرریز افقی
    assert d._kpi_cols == 3
    assert [d.kpi_grid.getItemPosition(i)[:2] for i in range(6)] == [
        (0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]
    content = d.scroll.widget()
    assert content.minimumSizeHint().width() <= d.scroll.viewport().width()
    assert d.scroll.horizontalScrollBar().maximum() == 0
    assert d.scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    # کارت حلقه/دونات نباید کشیده شود
    assert d.donut.height() == 190
    assert d.donut.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Fixed
    for canvas in (d.phase_chart, d.donut, d.heat_chart):
        assert not canvas.grab().isNull()

    # --- ردیف‌های ددلاین: همان ترتیب/محتوا، برچسب تک‌خطی، ارتفاع کامل
    dl = d.deadline_list
    assert dl.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    all_open = [x for x in store.all_deadlines() if not x["done"]]
    upcoming = [x for x in all_open if 0 <= (x["date"] - today).days <= 30]
    overdue = sorted((x for x in all_open if (x["date"] - today).days < 0),
                     key=lambda x: x["date"], reverse=True)
    shown = (overdue[:4] + upcoming)[:12]
    assert dl.count() == len(shown), (dl.count(), len(shown))
    assert all(x["title"] != "ددلاین انجام‌شده تست" for x in shown)
    seen_badges = []
    for i, entry in enumerate(shown):
        item = dl.item(i)
        row = dl.itemWidget(item)
        assert row is not None, i
        badge = row.findChild(DeadlineBadge)
        assert badge is not None, i
        expected_label, _kind = jalali.deadline_label(entry["date"], today)
        expected_text = f"{expected_label} • {jalali.format_jalali(entry['date'])}"
        assert badge.text() == expected_text, (badge.text(), expected_text)
        seen_badges.append(badge.text())
        # برچسب در عرض کارت ۱۱۲۰ نباید دوخطی/بریده شود
        assert badge.sizeHint().height() >= 20
        assert badge.width() >= badge.sizeHint().width() - 1, (
            badge.width(), badge.sizeHint().width(), badge.text())
        assert abs(item.sizeHint().height() - row.height()) <= 1, (
            i, item.sizeHint().height(), row.height())
        assert item.sizeHint().height() >= row.minimumSizeHint().height()
    for title, delta in (("ددلاین عقب‌افتاده تست", -3), ("ددلاین امروز تست", 0),
                         ("ددلاین نزدیک تست", 5)):
        label, _ = jalali.deadline_label(today + _dt.timedelta(days=delta), today)
        assert f"{label} • {jalali.format_jalali(today + _dt.timedelta(days=delta))}" in seen_badges
    row_texts = []
    for i in range(dl.count()):
        row = dl.itemWidget(dl.item(i))
        if row is not None:
            row_texts.extend(lbl.text() for lbl in row.findChildren(QLabel))
    assert all("ددلاین انجام‌شده تست" not in t for t in row_texts)

    # --- ردیف‌های ماموریت: wordWrap و ارتفاع مطابق محتوای شکسته‌شده
    ms = d.mission_list
    assert ms.wordWrap() is True
    assert ms.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    assert ms.count() == len(store.missions), (ms.count(), len(store.missions))
    vp_w = ms.viewport().width()
    for i in range(ms.count()):
        item = ms.item(i)
        row = ms.itemWidget(item)
        assert row is not None, i
        lbl = row.findChild(QLabel)
        assert lbl is not None and lbl.wordWrap() is True
        assert abs(item.sizeHint().height() - row.height()) <= 1, (
            i, item.sizeHint().height(), row.height())
        lay = row.layout()
        if lay is not None and lay.hasHeightForWidth():
            assert lay.heightForWidth(vp_w - 12) <= item.sizeHint().height() + 1, i

    # --- عرض زیاد ۱۴۸۰: شش KPI در یک ردیف
    window.resize(1480, 900)
    window.navigate("dashboard")
    flush(app)
    assert d._kpi_cols == 6
    assert all(d.kpi_grid.getItemPosition(i)[0] == 0 for i in range(6))
    assert d.scroll.widget().minimumSizeHint().width() <= d.scroll.viewport().width()
    assert d.scroll.horizontalScrollBar().maximum() == 0
    assert d.donut.height() == 190
    for i in range(dl.count()):
        item = dl.item(i)
        row = dl.itemWidget(item)
        if row is not None:
            assert abs(item.sizeHint().height() - row.height()) <= 1, i

    # --- برگشت به عرض کم: چیدمان دوباره ۳×۲ و ردیف‌ها سالم
    window.resize(1120, 700)
    window.navigate("dashboard")
    flush(app)
    assert d._kpi_cols == 3
    assert [d.kpi_grid.getItemPosition(i)[:2] for i in range(6)] == [
        (0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]
    for i in range(dl.count()):
        item = dl.item(i)
        row = dl.itemWidget(item)
        if row is not None:
            assert abs(item.sizeHint().height() - row.height()) <= 1, i

    # --- نمودارها: sizeHint استاندارد، حداقل عرض آزاد و رسم در فضای کم/خالی
    canvas = charts.make_canvas()
    assert canvas.sizeHint().width() >= 400 and canvas.sizeHint().height() >= 180
    assert canvas.minimumSizeHint().width() <= 0
    charts.barh_phases(canvas, [], [])
    assert not canvas.grab().isNull()
    charts.donut_status(canvas, 0, 0, 0)
    assert not canvas.grab().isNull()
    small = charts.make_canvas()
    small.resize(180, 150)
    charts.heatmap_activity(small, {}, 30)
    assert not small.grab().isNull()
    charts.heatmap_activity(small, {today: 45}, 30)
    assert not small.grab().isNull()
    print("  dashboard layout/deadlines OK")


def test_goals_and_roadmap_no_ghost_rows(app, window, store, today):
    """رفرش اهداف/رودمپ نباید ردیف تکراری/شبح باقی بگذارد؛ ستون‌بندی درخت رودمپ."""
    for title, repeat in (("ماموریت روزانه تست", models.REPEAT_DAILY),
                          ("ماموریت هفتگی تست", models.REPEAT_WEEKLY),
                          ("ماموریت ماهانه تست", models.REPEAT_MONTHLY)):
        store.missions.append(models.Mission(title=title, repeat=repeat))
    store.save()
    window.navigate("goals")
    flush(app)
    gp = window.goals_page
    for _ in range(3):
        gp.refresh_missions()
        flush(app)
    holder = gp.missions_container.parentWidget()
    rows = holder.findChildren(MissionRow)
    assert len(rows) == len(store.missions), (len(rows), len(store.missions))
    assert len(gp.findChildren(MissionRow)) == len(store.missions)
    # تب ماموریت‌ها فعال نیست؛ ردیف‌های زنده مخفیِ صریح نیستند (شبح‌ها hide شده‌اند)
    assert all(not r.isHidden() for r in rows)
    assert gp.missions_container.count() == len(store.missions) + 1  # + stretch
    # حذف یک ماموریت → ردیف قدیمی نباید شبح‌وار بماند
    removed = store.missions.pop()
    gp.refresh_missions()
    flush(app)
    rows = holder.findChildren(MissionRow)
    assert len(rows) == len(store.missions) == gp.missions_container.count() - 1
    assert all(r.mission.id != removed.id for r in rows)
    assert all(not r.isHidden() for r in rows)

    # --- رودمپ: پنل فازها و درخت بعد از چند رفرش بدون ردیف/نوار تکراری
    best = max(store.roadmaps, key=lambda r: len(r.phases))
    assert best.phases
    store.set_active_roadmap(best.id)
    store.save()
    window.navigate("roadmap")
    flush(app)
    rp = window.roadmap_page
    rp.search_input.setText("")
    rp.status_filter.setCurrentIndex(0)
    for _ in range(3):
        rp.refresh()
        flush(app)
    ph_holder = rp.phase_lay.parentWidget()
    assert rp.phase_lay.count() == len(best.phases) + 1, rp.phase_lay.count()
    assert len(ph_holder.findChildren(QProgressBar)) == len(best.phases)
    assert rp.tree.topLevelItemCount() == len(best.phases)
    header = rp.tree.header()
    assert header.stretchLastSection() is False
    assert header.sectionResizeMode(0) == QHeaderView.ResizeMode.Stretch
    for col in (1, 2, 3, 4):
        assert header.sectionResizeMode(col) == QHeaderView.ResizeMode.Fixed
    assert [rp.tree.columnWidth(c) for c in (1, 2, 3, 4)] == [98, 118, 62, 92]

    # فیلتر بدون نتیجه → پیام جایگزین؛ حذف فیلتر → بازگشت درخت و پنل سالم
    rp.search_input.setText("zzz-هیچ-نتیجه‌ای-نیست")
    flush(app)
    assert rp.tree.topLevelItemCount() == 1
    assert "پیدا نشد" in rp.tree.topLevelItem(0).text(0)
    rp.search_input.setText("")
    flush(app)
    assert rp.tree.topLevelItemCount() == len(best.phases)
    assert rp.phase_lay.count() == len(best.phases) + 1
    assert len(ph_holder.findChildren(QProgressBar)) == len(best.phases)
    print("  goals/roadmap refresh OK")


def test_achievements_tab_and_badge(app, window, store, today):
    """تب دستاوردها: حالت خالی، ردیف‌های کارتی و ترتیب تاریخ؛ رفتار DeadlineBadge."""
    window.navigate("goals")
    flush(app)
    gp = window.goals_page
    store.achievements.clear()
    gp.refresh_achievements()
    flush(app)
    assert gp.ach_list.count() == 1
    empty_item = gp.ach_list.item(0)
    assert empty_item.text() == "اولین دستاوردت رو ثبت کن! 🏅"
    assert bool(empty_item.textAlignment() & Qt.AlignmentFlag.AlignHCenter)
    assert empty_item.sizeHint().height() == 80

    older = models.Achievement(title="نمره ۲۰ کارگاه", date=today - _dt.timedelta(days=5),
                               category="🎯 درسی", notes="توضیح کوتاه")
    newer = models.Achievement(
        title="مدال المپیاد تست — " + "عنوان طولانی برای شکستن خطوط کارت دستاورد " * 2,
        date=today - _dt.timedelta(days=1), category="🏆 مسابقه",
        notes="یادداشت خیلی طولانی برای تست ارتفاع ردیف کارت دستاوردها که باید به‌درستی محاسبه شود " * 2)
    store.achievements.extend([older, newer])
    store.save()
    gp.refresh_achievements()
    flush(app)
    tabs = gp.findChild(QTabWidget)
    assert tabs is not None and tabs.count() == 3
    tabs.setCurrentIndex(2)  # تب دستاوردها
    flush(app)
    assert gp.ach_list.count() == 2
    vp_w = gp.ach_list.viewport().width()
    for i in range(2):
        item = gp.ach_list.item(i)
        card = gp.ach_list.itemWidget(item)
        assert card is not None and card.objectName() == "card", i
        h = item.sizeHint().height()
        assert h >= card.minimumSizeHint().height(), (i, h, card.minimumSizeHint().height())
        lay = card.layout()
        if lay is not None and lay.hasHeightForWidth():
            assert h >= lay.heightForWidth(vp_w - 12) - 1, (i, h, lay.heightForWidth(vp_w - 12))
        assert h >= 60, (i, h)
        assert abs(card.height() - h) <= 1, (i, card.height(), h)
    first_texts = " ".join(lbl.text() for lbl in
                           gp.ach_list.itemWidget(gp.ach_list.item(0)).findChildren(QLabel))
    assert "مدال المپیاد تست" in first_texts and "🏆 مسابقه" in first_texts
    second_texts = " ".join(lbl.text() for lbl in
                            gp.ach_list.itemWidget(gp.ach_list.item(1)).findChildren(QLabel))
    assert "نمره ۲۰ کارگاه" in second_texts and "🎯 درسی" in second_texts

    # DeadlineBadge: متن بلند تک‌خطی در sizeHint و شکستن خط در فضای کم
    badge = DeadlineBadge()
    label = "۱۲ روز مانده • ۱۴۰۵/۱۰/۱۶"
    badge.set_deadline(label, "soon")
    fm = badge.fontMetrics()
    assert badge.sizeHint().width() == fm.horizontalAdvance(label) + 18
    assert badge.sizeHint().height() >= 20
    assert badge.wordWrap() is True
    badge.resize(80, 30)
    assert badge.heightForWidth(80) >= fm.height()
    print("  achievements/badge OK")


def test_themes_and_pdf_export(app, window, store, tmp):
    """تم‌ها: تعویض زنده، بازسازی صفحات، ماندگاری؛ خروجی PDF از تنظیمات."""
    import re
    from pro_planner.ui import settings_page as settings_mod

    names = theme.theme_names()
    assert len(names) >= 4, names
    window.navigate("settings")
    flush(app)
    sp = window.settings_page
    assert set(sp._theme_buttons) == set(names)
    assert sp.btn_pdf_report.text() == "📄 گزارش PDF"

    # تعویض تم از داخل تنظیمات (پیش‌فرض + چند تم دیگر)
    start_theme = theme.current_theme()
    targets = [n for n in names if n != start_theme][:4]
    assert len(targets) >= 3
    for name in targets:
        old_sp = window.settings_page
        old_monthly = window.monthly_plan_page
        btn = old_sp._theme_buttons[name]
        assert not btn.isChecked(), name
        btn.click()
        flush(app)
        assert theme.current_theme() == name
        assert store.settings["theme"] == name
        assert theme.ACCENT in app.styleSheet()
        # صفحه فعلی حفظ شده و صفحات با تم جدید بازسازی شده‌اند
        assert window.stack.currentWidget() is window.settings_page
        assert window.stack.currentWidget() is not old_sp
        assert window.settings_page is not old_sp
        assert window.settings_page._theme_buttons[name].isChecked()
        assert window.settings_page.theme_hint.text() == \
            f"تم فعلی: {theme.theme_label(name)}"
        assert window.monthly_plan_page is not old_monthly
        pal = theme.monthly_palette()
        assert pal["TEAL"] in window.monthly_plan_page.sheet.styleSheet()
        assert theme.TEXT in window.pomodoro.time_label.styleSheet()
        assert theme.ACCENT_2 in window.pomodoro.mode_label.styleSheet()

    # ماندگاری تم در استور و اعمال خودکار در پنجره جدید
    chosen = store.settings["theme"]
    assert Store(tmp).settings["theme"] == chosen
    window2 = MainWindow(Store(tmp), tmp)
    try:
        assert theme.current_theme() == chosen
        assert window2.settings_page._theme_buttons[chosen].isChecked()
        assert theme.ACCENT in app.styleSheet()
    finally:
        window2.close()
        window2.deleteLater()
        flush(app)

    # بازگشت به تم پیش‌فرض (بازسازی همگام)
    window.set_theme(theme.DEFAULT_THEME)
    flush(app)
    assert theme.current_theme() == theme.DEFAULT_THEME
    assert window.settings_page._theme_buttons[theme.DEFAULT_THEME].isChecked()

    # خروجی PDF از دکمه تنظیمات (افزوده‌شدن پسوند و بازشدن فایل)
    window.navigate("settings")
    flush(app)
    sp = window.settings_page
    pdf_base = os.path.join(tmp, "settings_report")
    opened = []

    class FakeFileDialog:
        @staticmethod
        def getSaveFileName(*_args, **_kwargs):
            return (pdf_base, "PDF (*.pdf)")

    class FakeMessageBox:
        @staticmethod
        def critical(*_args, **_kwargs):
            raise AssertionError("PDF export failed unexpectedly")

    orig_fd = settings_mod.QFileDialog
    orig_open = settings_mod._open_path
    orig_mb = settings_mod.QMessageBox
    try:
        settings_mod.QFileDialog = FakeFileDialog
        settings_mod._open_path = lambda p: opened.append(p)
        settings_mod.QMessageBox = FakeMessageBox
        sp.btn_pdf_report.click()
        flush(app)
    finally:
        settings_mod.QFileDialog = orig_fd
        settings_mod._open_path = orig_open
        settings_mod.QMessageBox = orig_mb
    pdf_path = pdf_base + ".pdf"
    assert os.path.exists(pdf_path)
    assert opened == [pdf_path]
    data = open(pdf_path, "rb").read()
    assert data.startswith(b"%PDF-")
    assert len(data) > 5000, len(data)
    assert len(re.findall(rb"/Type\s*/Page\b", data)) >= 1

    # خروجی PDF برای استور خالی هم باید فایل معتبر بسازد
    empty_dir = os.path.join(tmp, "empty_store")
    os.makedirs(empty_dir, exist_ok=True)
    empty_pdf = os.path.join(tmp, "empty_report.pdf")
    reports.export_pdf_report(Store(empty_dir), empty_pdf)
    empty_data = open(empty_pdf, "rb").read()
    assert empty_data.startswith(b"%PDF-") and len(empty_data) > 2000
    print("  themes/PDF export OK:", os.path.getsize(pdf_path), "bytes")


def run():
    app = QApplication(sys.argv)
    theme.setup_application(app)
    app.setStyleSheet(stylesheet())
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    with tempfile.TemporaryDirectory() as tmp:
        store = Store(tmp)
        imported = []
        fixtures = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
        for fname, custom in (("ai_planner_data.json", None),
                              ("migration_planner_data.json", "مهاجرت آلمان"),
                              ("university_data.json", None)):
            path = os.path.join(fixtures, fname)
            if os.path.exists(path):
                result = store.import_external_file(path, as_roadmap_name=custom or "")
                imported.append(result["kind"])
        assert imported == ["ai_planner", "migration", "university"], imported

        window = MainWindow(store, tmp)
        window.show()
        app.processEvents()

        # سوییچ بین همه صفحات
        for key in ("daily_plan", "monthly_plan", "deadlines", "study", "roadmap",
                    "university", "goals", "settings", "dashboard"):
            window.navigate(key)
            app.processEvents()
        print("  pages OK")

        # ددلاین دستی + فیلتر منبع + ایمپورت جیسون
        import json as _json
        import datetime as _dt0
        store.deadlines.append(models.Deadline(
            title="ارسال مدرک زبان", date=_dt0.date.today() + _dt0.timedelta(days=1),
            source=models.SOURCE_MANUAL, kind="manual", category="✈️ مهاجرت"))
        dl_file = os.path.join(tmp, "test_dl.json")
        with open(dl_file, "w", encoding="utf-8") as f:
            _json.dump([{"title": "آزمون آیلتس", "date": "2026-12-01"}], f, ensure_ascii=False)
        assert store.import_deadlines_file(dl_file) == 1
        store.save()
        window.deadlines_page.refresh()
        app.processEvents()
        assert "test_dl" in store.deadline_sources()
        assert len(store.all_deadlines()) >= 3  # فایل + دستی + تسک‌ها
        print("  deadlines OK")

        # ثبت مطالعه دستی + صفحه مطالعه
        store.add_study_log(minutes=40, topic="فصل ۱ گرامر B1", category="🗣 زبان",
                            source="manual")
        store.save()
        window.study_page.refresh()
        app.processEvents()
        stats = store.study_stats()
        assert stats["today"] == 40, stats
        assert stats["sessions"] == 1
        print("  study OK")

        # برنامه روزانه: افزودن، انجام، حذف
        from pro_planner.core.models import PlannedActivity
        import datetime as _dt
        today = _dt.date.today()
        store.add_planned(PlannedActivity(date=today, title="حل تمرین ساختمان داده",
                                          time="10:00", duration_min=90, category="📚 درس"))
        store.add_planned(PlannedActivity(date=today, title="جیم", time="18:30",
                                          duration_min=60, category="🏋️ ورزش"))
        tomorrow = today + _dt.timedelta(days=1)
        store.add_planned(PlannedActivity(date=tomorrow, title="جلسه پروژه", time="14:00",
                                          duration_min=45, category="💻 پروژه"))
        store.save()
        window.navigate("daily_plan")
        app.processEvents()
        page = window.daily_plan_page
        stats = store.planned_stats(today)
        assert stats["total"] == 2 and stats["minutes"] == 150, stats
        store.planned_for(today)[0].done = True
        assert store.planned_stats(today)["done"] == 1
        page.select_day(tomorrow)
        app.processEvents()
        assert len(store.planned_for(tomorrow)) == 1
        page.select_day(today)
        app.processEvents()
        print("  daily plan OK")

        # تغییر وضعیت یک تسک
        rm = store.active_roadmap()
        task = next(t for t in rm.all_tasks() if not t.is_done)
        task.status = models.STATUS_DONE
        store.save()
        window.refresh_dashboard()
        app.processEvents()
        assert rm.stats()["done"] >= 14
        print("  task toggle OK")

        # ماموریت و هدف و دستاورد
        store.missions.append(models.Mission(title="۳۰ دقیقه آلمانی", repeat=models.REPEAT_DAILY))
        store.goals.append(models.Goal(title="قبولی TU Berlin", progress_pct=40))
        store.achievements.append(models.Achievement(title="نمره ۲۰ کارگاه", category="🎯 درسی"))
        store.add_study_log(minutes=90, roadmap_id=rm.id, task_activity="Airflow",
                            topic="Airflow", source="pomodoro")
        store.save()
        window.reload_all()
        app.processEvents()
        print("  missions/goals/achievements OK")

        # تست‌های رگرسیون UI (دیالوگ‌ها، تقویم، چیدمان داشبورد، رفرش بدون شبح، دستاوردها)
        flush(app)
        test_dialogs_and_dates(app, window, store, today)
        test_daily_calendar_and_layout(app, window, store, today)
        test_daily_planner_redesign(app, window, store, today)
        test_monthly_planner(app, window, store, today)
        test_monthly_planner_add_rows(app, window, store, today)
        test_dashboard_layout_and_deadlines(app, window, store, today)
        test_goals_and_roadmap_no_ghost_rows(app, window, store, today)
        test_achievements_tab_and_badge(app, window, store, today)

        # گزارش HTML و CSV
        html_path = os.path.join(tmp, "report.html")
        reports.export_html_report(store, html_path)
        assert os.path.getsize(html_path) > 2000
        csv_path = os.path.join(tmp, "tasks.csv")
        reports.export_tasks_csv(store, csv_path)
        uni_csv = os.path.join(tmp, "uni.csv")
        reports.export_university_csv(store, uni_csv)
        print("  reports OK:", os.path.getsize(html_path), "bytes html")

        # تم‌های رنگ و خروجی PDF
        test_themes_and_pdf_export(app, window, store, tmp)

        # سوییچ رودمپ
        window.navigate("roadmap")
        app.processEvents()
        mig = next(r for r in store.roadmaps if r.kind == "migration")
        store.set_active_roadmap(mig.id)
        window.roadmap_page.refresh()
        app.processEvents()
        assert store.active_roadmap().kind == "migration"
        print("  roadmap switch OK")

        window.close()
    print("\nALL UI TESTS PASSED ✅")


if __name__ == "__main__":
    run()
