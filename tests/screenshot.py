"""اسکرین‌شات صفحات اپ برای مستندات و بازبینی بصری."""
import datetime as _dt
import os
import shutil
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(TESTS_DIR)
PARENT = os.path.dirname(PROJECT)
sys.path.insert(0, PARENT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from pro_planner.core import jalali, models
from pro_planner.core.store import Store
from pro_planner.ui.theme import stylesheet
from pro_planner.ui.main_window import MainWindow

FIXTURES = os.path.join(TESTS_DIR, "fixtures")
OUT = os.path.join(PROJECT, "screenshots")
os.makedirs(OUT, exist_ok=True)


def _seed_planners(store: Store, today: _dt.date):
    """داده نمونه برای نمایش پلنر روزانه و ماهانه در اسکرین‌شات‌ها."""
    daily = models.DailyPlan(
        date=today,
        goals=[
            "تحویل تمرین Airflow",
            "مرور ۵۰ لغت آلمانی",
            "حل ۳ مسئله ساختمان داده",
        ],
        priorities=[True, False, False],
        mood=3,
        water=3,
        todos=[
            models.DailyTodo("ساخت DAG جریان داده", done=True),
            models.DailyTodo("تمرین گرامر Perfekt", done=True),
            models.DailyTodo("حل تمرین درخت‌ها", done=False),
            models.DailyTodo("مرور فلش‌کارت‌های آلمانی", done=False),
        ],
        schedule=[
            "", "", "ورزش صبحگاهی و صبحانه", "", "جلسه پروژه ETL",
            "", "تمرین آلمانی A2", "", "", "", "حل تمرین ساختمان داده",
            "", "", "مطالعه آیلتس", "", "", "",
        ],
        notes="امروز روی تمرین ETL تمرکز کردم؛ فردا تست‌های pipeline را کامل کنم.",
        review=[True, True, False],
    )
    store.set_daily_plan(daily)

    jy, jm, _jd = jalali.date_to_jalali(today)
    monthly = models.MonthlyPlan(
        jy=jy,
        jm=jm,
        priorities=[
            "تحویل تمرین Airflow",
            "مرور آلمانی A2",
            "حل تمرین ساختمان داده",
            "پروژه ETL",
            "آمادگی آیلتس",
            "مطالعه مقاله",
            "ورزش روزانه",
            "پیگیری اپلای",
            "مرور هفتگی",
            "استراحت و بازیابی",
        ],
        habits=[
            models.MonthlyHabit("۳۰ دقیقه آلمانی", True),
            models.MonthlyHabit("مطالعه ۲ ساعته", True),
            models.MonthlyHabit("ورزش", False),
            models.MonthlyHabit("آب کافی", True),
            models.MonthlyHabit("خواب منظم", False),
            models.MonthlyHabit("بدون شبکه اجتماعی", False),
            models.MonthlyHabit("مدیتیشن", True),
            models.MonthlyHabit("مرور برنامه روز", True),
            models.MonthlyHabit("صبح‌ها زود بیدار", False),
            models.MonthlyHabit("ثبت پیشرفت", True),
        ],
        notes="این ماه روی جمع‌بندی پروژه ETL و آماده‌سازی مدارک تمرکز می‌کنم.",
    )
    for row, days in ((0, (1, 2, 3, 4, 5)), (1, (1, 2, 4, 7, 8, 9)),
                      (2, (3, 5, 8)), (3, (2, 5, 9)), (5, (4, 6, 7))):
        for day in days:
            if day <= jalali.jalali_month_days(jy, jm):
                monthly.toggle_mark(row, day)
    store.set_monthly_plan(monthly)


def run():
    app = QApplication(sys.argv)
    app.setStyleSheet(stylesheet())

    demo_dir = os.path.join("/tmp" if os.path.isdir("/tmp") else tempfile.gettempdir(),
                            "pro_planner_docs_demo")
    if os.path.isdir(demo_dir):
        shutil.rmtree(demo_dir, ignore_errors=True)
    os.makedirs(demo_dir, exist_ok=True)
    try:
        store = Store(demo_dir)
        store.import_external_file(os.path.join(FIXTURES, "ai_planner_data.json"), "AI و دیتا")
        store.import_external_file(os.path.join(FIXTURES, "migration_planner_data.json"), "مهاجرت آلمان")
        store.import_external_file(os.path.join(FIXTURES, "university_data.json"))
        store.missions.append(models.Mission(title="۳۰ دقیقه آلمانی", repeat=models.REPEAT_DAILY))
        store.missions.append(models.Mission(title="مرور ۱۰ فلش‌کارت", repeat=models.REPEAT_DAILY))
        store.goals.append(models.Goal(title="قبولی TU Berlin", progress_pct=40, category="تحصیلی"))
        store.goals.append(models.Goal(title="تکمیل پروژه ETL", progress_pct=65, category="پروژه"))
        store.goals.append(models.Goal(title="نمره ۷.۵ آیلتس", progress_pct=25, category="زبان"))
        store.achievements.append(models.Achievement(title="نمره ۲۰ کارگاه کامپیوتر",
                                                     category="🎯 درسی"))
        store.achievements.append(models.Achievement(title="۳۰ روز مطالعه پیوسته",
                                                     category="🔥 عادت"))
        store.add_study_log(minutes=90, task_activity="Airflow DAG")
        today = _dt.date.today()
        store.add_planned(models.PlannedActivity(date=today, title="حل تمرین ساختمان داده",
                                                 time="10:00", duration_min=90, category="📚 درس"))
        store.add_planned(models.PlannedActivity(date=today, title="تمرین آلمانی A2",
                                                 time="17:30", duration_min=45, category="🗣 زبان"))
        store.add_planned(models.PlannedActivity(date=today, title="کدنویسی پروژه ETL",
                                                 time="20:00", duration_min=120, category="💻 پروژه"))
        store.add_planned(models.PlannedActivity(date=today + _dt.timedelta(days=2),
                                                 title="جلسه پروژه", time="14:00",
                                                 duration_min=45, category="💻 پروژه"))
        store.save()

        # ددلاین‌های نمونه (دستی + فایل)
        store.deadlines.append(models.Deadline(
            title="ارسال مدرک زبان به uni-assist", date=today + _dt.timedelta(days=5),
            source=models.SOURCE_MANUAL, kind="manual", category="✈️ مهاجرت"))
        store.deadlines.append(models.Deadline(
            title="تمدید پاسپورت", date=today - _dt.timedelta(days=2),
            source=models.SOURCE_MANUAL, kind="manual", category="📌 دیگر"))
        dl_file = os.path.join(demo_dir, "deadlines_sample.json")
        import json as _json
        with open(dl_file, "w", encoding="utf-8") as f:
            _json.dump([
                {"title": "آزمون آیلتس", "date": "2026-11-20", "category": "🗣 آزمون زبان"},
                {"title": "پرداخت شهریه ترم زمستانی", "deadline": "2026-10-10"},
            ], f, ensure_ascii=False)
        store.import_deadlines_file(dl_file)

        # جلسات مطالعه نمونه
        store.add_study_log(minutes=50, topic="فصل ۳ ساختمان داده — درخت‌ها",
                            category="📚 درس", source="manual")
        store.add_study_log(minutes=30, topic="گرامر آلمانی — Perfekt",
                            category="🗣 زبان", source="manual",
                            date=today - _dt.timedelta(days=1))
        store.add_study_log(minutes=25, topic="ETL Pipeline", source="pomodoro",
                            date=today - _dt.timedelta(days=2))
        _seed_planners(store, today)
        store.save()

        window = MainWindow(store, demo_dir)
        window.resize(1480, 900)
        window.show()
        app.processEvents()

        for key, name in (("dashboard", "1_dashboard"), ("daily_plan", "2_daily_plan"),
                          ("monthly_plan", "3_monthly_plan"), ("roadmap", "4_roadmap"),
                          ("university", "5_university"), ("goals", "6_goals"),
                          ("deadlines", "7_deadlines"), ("study", "8_study"),
                          ("settings", "9_settings")):
            window.navigate(key)
            app.processEvents()
            app.processEvents()
            pix = window.grab()
            pix.save(os.path.join(OUT, f"{name}.png"))
            print("saved", name)
        window.close()
        app.processEvents()
    finally:
        shutil.rmtree(demo_dir, ignore_errors=True)


if __name__ == "__main__":
    run()
