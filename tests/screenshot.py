"""اسکرین‌شات صفحات اپ برای بازبینی بصری."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt6.QtWidgets import QApplication

from pro_planner.core import models
from pro_planner.core.store import Store
from pro_planner.ui.theme import stylesheet
from pro_planner.ui.main_window import MainWindow

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
OUT = os.path.join(PROJECT, "screenshots")
os.makedirs(OUT, exist_ok=True)


def run():
    app = QApplication(sys.argv)
    app.setStyleSheet(stylesheet())

    with tempfile.TemporaryDirectory() as tmp:
        store = Store(tmp)
        store.import_external_file(os.path.join(FIXTURES, "ai_planner_data.json"), "AI و دیتا")
        store.import_external_file(os.path.join(FIXTURES, "migration_planner_data.json"), "مهاجرت آلمان")
        store.import_external_file(os.path.join(FIXTURES, "university_data.json"))
        store.missions.append(models.Mission(title="۳۰ دقیقه آلمانی", repeat=models.REPEAT_DAILY))
        store.goals.append(models.Goal(title="قبولی TU Berlin", progress_pct=40, category="تحصیلی"))
        store.achievements.append(models.Achievement(title="نمره ۲۰ کارگاه کامپیوتر",
                                                     category="🎯 درسی"))
        store.add_study_log(minutes=90, task_activity="Airflow DAG")
        import datetime as _dt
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
        dl_file = os.path.join(tmp, "deadlines_sample.json")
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
        store.save()

        window = MainWindow(store, tmp)
        window.resize(1480, 900)
        window.show()
        app.processEvents()

        for key, name in (("dashboard", "1_dashboard"), ("daily_plan", "5_daily_plan"),
                          ("deadlines", "6_deadlines"), ("study", "7_study"),
                          ("roadmap", "2_roadmap"),
                          ("university", "3_university"), ("goals", "4_goals")):
            window.navigate(key)
            app.processEvents()
            app.processEvents()
            pix = window.grab()
            pix.save(os.path.join(OUT, f"{name}.png"))
            print("saved", name)
        window.close()


import tempfile  # noqa: E402

if __name__ == "__main__":
    run()
