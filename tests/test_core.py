"""تست دود هسته پلنر (بدون PyQt) — اجرا: python -m pro_planner.tests.test_core"""
import datetime as _dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pro_planner.core import jalali, models, store  # noqa: E402
from pro_planner.features import reports  # noqa: E402
from pro_planner.ui import theme  # noqa: E402

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PARENT = os.path.dirname(PROJECT)
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def _find(name: str) -> str | None:
    for base in (FIXTURES, PROJECT, PARENT, os.path.join(PROJECT, "..")):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return p
    return None


def test_jalali():
    j = jalali.gregorian_to_jalali(2026, 9, 30)
    assert j == (1405, 7, 8), j
    g = jalali.jalali_to_gregorian(1405, 7, 8)
    assert g == (2026, 9, 30), g
    # ۱۴۰۵/۰۷/۰۸ = ۲۰۲۶-۰۹-۳۰ = چهارشنبه
    assert jalali.format_jalali(jalali.jalali_to_date(1405, 7, 8),
                                with_weekday=True).startswith("چهارشنبه")
    # ۲۰۲۶-۱۰-۰۱ = پنجشنبه
    import datetime as _dt
    assert jalali.format_jalali(_dt.date(2026, 10, 1), with_weekday=True).startswith("پنجشنبه")
    print("  jalali OK:", jalali.format_jalali(jalali.jalali_to_date(1405, 7, 8), with_weekday=True))


def test_import_all_formats():
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        files = {
            "ai_planner_data.json": None,
            "migration_planner_data.json": "مهاجرت آلمان",
            "university_data.json": None,
        }
        for fname, custom in files.items():
            path = _find(fname)
            assert path, f"فایل {fname} پیدا نشد"
            result = st.import_external_file(path, as_roadmap_name=custom or "")
            print(f"  import {fname}: {result}")

        assert len(st.roadmaps) == 2, [r.name for r in st.roadmaps]
        ai = next(r for r in st.roadmaps if r.kind == "education")
        mig = next(r for r in st.roadmaps if r.kind == "migration")
        assert len(ai.phases) == 10, len(ai.phases)
        assert len(mig.phases) == 10, len(mig.phases)
        assert len(st.university.semesters) == 3
        assert len(ai.all_tasks()) == 79
        assert len(mig.all_tasks()) == 10

        # فرمت مهاجرت: ددلاین‌ها خوانده شده باشند
        assert mig.all_tasks()[0].deadline is not None

        # معدل
        gpa = st.university.overall_gpa()
        assert 15.0 < gpa < 20.0, gpa
        print(f"  GPA: {gpa:.2f} | units passed: {st.university.total_passed_credits()}")

        st.save()
        assert os.path.exists(os.path.join(tmp, "planner_store.json"))

        # round-trip اکسپورت
        for rm in st.roadmaps:
            compat = "migration" if rm.kind == "migration" else "ai_planner"
            out = os.path.join(tmp, f"export_{compat}.json")
            st.export_roadmap(rm.id, out, compat=compat)
            with open(out, encoding="utf-8") as f:
                exported = json.load(f)
            with open(_find("ai_planner_data.json"), encoding="utf-8") as f:
                original = json.load(f) if compat == "ai_planner" else None
            if original is not None:
                assert len(exported) == len(original)
                for o, e in zip(original, exported):
                    assert o["phase"] == e["phase"] and o["activity"] == e["activity"]
                    assert o["status"] == e["status"]
        print("  export round-trip OK")

        # بارگذاری مجدد
        st2 = store.Store(tmp)
        assert len(st2.roadmaps) == 2
        assert len(st2.university.semesters) == 3
        print("  reload OK")


def test_planned():
    """برنامه‌ریز روزانه."""
    import datetime as _dt
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        today = _dt.date.today()
        st.add_planned(models.PlannedActivity(date=today, title="مطالعه SQL", time="09:00",
                                              duration_min=60, category="📚 درس"))
        st.add_planned(models.PlannedActivity(date=today, title="ورزش", time="18:00",
                                              duration_min=45, category="🏋️ ورزش"))
        other = today + _dt.timedelta(days=40)
        st.add_planned(models.PlannedActivity(date=other, title="دیدار دکتر"))
        st.save()

        st2 = store.Store(tmp)
        assert len(st2.planned) == 3
        items = st2.planned_for(today)
        assert [i.time for i in items] == ["09:00", "18:00"]  # مرتب بر اساس ساعت
        stats = st2.planned_stats(today)
        assert stats["total"] == 2 and stats["minutes"] == 105
        month_map = st2.planned_in_month(today.year, today.month)
        assert today in month_map
        assert st2.remove_planned(items[0].id)
        print("  planned OK:", stats)


def test_deadlines():
    """ددلاین‌های دستی + ایمپورت جیسون + ترکیب با تسک‌ها."""
    import datetime as _dt
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        # دستی
        st.deadlines.append(models.Deadline(
            title="ارسال مدرک زبان", date=_dt.date(2026, 11, 5),
            source=models.SOURCE_MANUAL, kind="manual", category="✈️ مهاجرت"))
        # از فایل جیسون
        dl_file = os.path.join(tmp, "my_deadlines.json")
        with open(dl_file, "w", encoding="utf-8") as f:
            json.dump([
                {"title": "آزمون آیلتس", "date": "2026-12-01"},
                {"title": "پرداخت شهریه", "deadline": "2026-10-15", "category": "دانشگاه"},
                {"activity": "مصاحبه سفارت", "deadline": "1405/08/20"},  # تاریخ شمسی
                {"title": "بدون تاریخ"},
            ], f, ensure_ascii=False)
        added = st.import_deadlines_file(dl_file)
        assert added == 3, added

        # تسک با ددلاین هم در ترکیب ظاهر شود
        path = _find("migration_planner_data.json")
        st.import_external_file(path, "مهاجرت آلمان")

        combined = st.all_deadlines()
        kinds = {c["kind"] for c in combined}
        assert {"manual", "file", "task"} <= kinds, kinds
        sources = st.deadline_sources()
        assert "my_deadlines" in sources and models.SOURCE_MANUAL in sources
        # مرتب‌سازی بر اساس نزدیکی
        diffs = [(c["date"] - _dt.date.today()).days for c in combined]
        assert diffs == sorted(diffs)

        st.save()
        st2 = store.Store(tmp)
        assert len(st2.deadlines) == 4
        assert st2.deadlines[0].source == models.SOURCE_MANUAL
        print("  deadlines OK:", len(combined), "مورد ترکیبی")


def test_study_logs():
    """موضوع + مدت + منبع + آمار."""
    import datetime as _dt
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        st.add_study_log(minutes=45, topic="فصل ۳ ساختمان داده", category="📚 درس",
                         source="manual")
        st.add_study_log(minutes=25, topic="Airflow DAG", source="pomodoro",
                         date=_dt.date.today() - _dt.timedelta(days=2))
        st.study_logs.append(models.StudyLog(
            date=_dt.date.today(), minutes=30, topic="ورودی قدیمی بدون فیلد جدید"))
        st.save()
        st2 = store.Store(tmp)
        stats = st2.study_stats()
        assert stats["today"] == 75, stats
        assert stats["total"] == 100
        assert stats["sessions"] == 3 and stats["active_days"] == 2
        assert st2.study_logs[0].topic == "فصل ۳ ساختمان داده"
        # هیت‌مپ همچنان کار می‌کند
        heat = st2.activity_heatmap(7)
        assert sum(heat.values()) == 100
        print("  study_logs OK:", stats)


def test_jalali_parse():
    """پارس تاریخ شمسی در ورودی دستی."""
    import datetime as _dt
    d = jalali.parse_deadline("1405/08/20")
    assert d is not None
    assert jalali.date_to_jalali(d) == (1405, 8, 20)
    d2 = jalali.parse_deadline("۱۴۰۵/۰۸/۲۰")  # ارقام فارسی
    assert d2 == d
    assert jalali.parse_deadline("2026-11-05") == _dt.date(2026, 11, 5)
    assert jalali.parse_deadline("not a date") is None
    print("  jalali parse OK:", jalali.format_jalali(d, with_weekday=True))


def test_stats():
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        path = _find("ai_planner_data.json")
        st.import_external_file(path)
        rm = st.roadmaps[0]
        stats = rm.stats()
        assert stats["total"] == 79
        # علامت‌گذاری اولین تسکِ انجام‌نشده (۱۳ تسک در جیسون Done هستند)
        assert rm.stats()["done"] == 13
        task = next(t for t in rm.all_tasks() if not t.is_done)
        task.status = models.STATUS_DONE
        assert rm.stats()["done"] == 14
        print("  stats OK:", stats)


def test_status_and_task_rules():
    """نرمال‌سازی وضعیت و هم‌خوانی وضعیت Done/Not Done با درصد پیشرفت."""
    assert models.normalize_status("done") == models.STATUS_DONE
    assert models.normalize_status("DONE") == models.STATUS_DONE
    assert models.normalize_status("انجام شد") == models.STATUS_DONE
    assert models.normalize_status("in progress") == models.STATUS_IN_PROGRESS
    assert models.normalize_status("doing") == models.STATUS_IN_PROGRESS
    assert models.normalize_status("not_done") == models.STATUS_NOT_DONE
    assert models.normalize_status("چیز عجیب") == models.STATUS_NOT_DONE
    assert models.normalize_status(None) == models.STATUS_NOT_DONE

    t = models.Task(activity="x", status="done", progress_pct=20)
    assert t.progress_pct == 100 and t.effective_progress() == 100 and t.is_done
    t2 = models.Task(activity="x", status="not_done", progress_pct=80)
    assert t2.progress_pct == 0 and t2.effective_progress() == 0 and not t2.is_done
    t3 = models.Task(activity="x", status="in progress", progress_pct=140)
    assert t3.progress_pct == 100 and t3.effective_progress() == 100
    t4 = models.Task(activity="x", status="ناشناخته", progress_pct=-5)
    assert t4.status == models.STATUS_NOT_DONE and t4.progress_pct == 0

    t5 = models.Task(activity="ی", status=models.STATUS_IN_PROGRESS, progress_pct=55,
                     category="🗣 زبان", deadline=_dt.date(2026, 11, 5), notes="نکته")
    r = models.Task.from_dict(t5.to_dict())
    assert (r.id, r.status, r.progress_pct, r.category, r.deadline, r.notes) == (
        t5.id, models.STATUS_IN_PROGRESS, 55, "🗣 زبان", _dt.date(2026, 11, 5), "نکته")

    # داده قدیمی بدون id و با تاریخ شمسی
    legacy = models.Task.from_dict({
        "phase": "ف", "activity": "a", "status": "In Progress", "progress_pct": "30",
        "deadline": "۱۴۰۵/۰۸/20", "notes": "n"})
    assert legacy.id and legacy.status == models.STATUS_IN_PROGRESS
    assert legacy.progress_pct == 30
    assert legacy.deadline == jalali.parse_deadline("1405/08/20")
    # خروجی سازگار با فرمت اصلی migration فیلدهای اضافه را ندارد
    compat = t5.to_dict(compat="migration")
    assert set(compat) == {"phase", "category", "activity", "deadline", "status", "notes", "created_at"}
    print("  status/task rules OK")


def test_university_gpa_rules():
    """قبولی با حداقل ۱۰، مردودی زیر ۱۰، و GPA وزنی روی همه دروس نمره‌دار."""
    passed = models.Course(name="الف", credits=3, grade=10.0)
    failed = models.Course(name="ب", credits=4, grade=9.9)
    zero = models.Course(name="ج", credits=2, grade=0)
    no_grade = models.Course(name="د", credits=3, grade=None)
    planned = models.Course(name="ه", credits=2, is_planned=True)
    assert passed.has_grade and passed.is_passed and not passed.is_failed
    assert passed.status_label == "گذرانده"
    assert failed.has_grade and failed.is_failed and not failed.is_passed
    assert failed.status_label == "مردود"
    assert not zero.has_grade and not zero.is_passed and not zero.is_failed
    assert zero.status_label == "جاری"
    assert not no_grade.has_grade and no_grade.status_label == "جاری"
    assert planned.status_label == "برنامه‌ریزی‌شده"

    sem1 = models.Semester(name="ترم ۱", year=2026, courses=[
        models.Course("الف", 3, 20.0), models.Course("ب", 2, 10.0),
        models.Course("ج", 4, 5.0), models.Course("د", 2, 0),
        models.Course("ه", 2, None),
    ])
    # نمره‌دارها: ۳+۲+۴=۹ واحد، امتیاز ۶۰+۲۰+۲۰=۱۰۰
    assert abs(sem1.gpa() - 100 / 9) < 1e-9, sem1.gpa()
    assert sem1.passed_credits() == 5  # ۳ واحد ۲۰ + ۲ واحد ۱۰ (نمره ۰ قبول نیست)
    assert sem1.total_credits() == 13

    sem2 = models.Semester(name="ترم ۲", year=2026, courses=[models.Course("و", 3, 20.0)])
    uni = models.University(semesters=[sem1, sem2])
    assert abs(uni.overall_gpa() - 160 / 12) < 1e-9, uni.overall_gpa()
    assert uni.total_passed_credits() == 8
    assert abs(uni.semesters[0].gpa() - sem1.gpa()) < 1e-9

    uni2 = models.University.from_dict(uni.to_dict())
    assert abs(uni2.overall_gpa() - uni.overall_gpa()) < 1e-9
    assert models.University().overall_gpa() == 0.0
    print("  university rules OK:", round(uni.overall_gpa(), 2))


def test_missions_sync_and_streaks():
    """همگام‌سازی دوره‌ای ماموریت‌ها، زنجیره پیوسته/گسسته و undo."""
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        m = models.Mission(title="روزانه", repeat=models.REPEAT_DAILY)
        st.missions.append(m)
        d1 = _dt.date(2026, 12, 25)
        assert st.toggle_mission(m, d1) is True
        assert m.done and m.streak == 1 and m.best_streak == 1 and m.last_done == d1.isoformat()
        # undo در همان روز
        assert st.toggle_mission(m, d1) is False
        assert not m.done and m.streak == 0
        assert st.toggle_mission(m, d1) is True and m.streak == 1
        # روز بعد: پیوسته → ۲
        d2 = d1 + _dt.timedelta(days=1)
        assert st.toggle_mission(m, d2) is True
        assert m.done and m.streak == 2 and m.best_streak == 2
        # همگام‌سازی روز بعد: done ریست ولی زنجیره (پیوسته با دیروز) حفظ
        d3 = d2 + _dt.timedelta(days=1)
        assert st.sync_missions(d3) is True
        assert not m.done and m.streak == 2
        # یک روز کامل غیبت → زنجیره صفر ولی رکورد بهترین حفظ
        d4 = d3 + _dt.timedelta(days=1)
        assert st.sync_missions(d4) is True
        assert m.streak == 0 and not m.done and m.best_streak == 2
        assert st.toggle_mission(m, d4) is True and m.streak == 1 and m.best_streak == 2

        # هفتگی (شنبه‌محور): شنبه ۲۰۲۶-۱۲-۲۶
        wm = models.Mission(title="هفتگی", repeat=models.REPEAT_WEEKLY)
        st.missions.append(wm)
        sat = _dt.date(2026, 12, 26)
        assert sat.weekday() == 5
        assert st.toggle_mission(wm, sat) is True and wm.streak == 1 and wm.done
        # همان هفته، روز بعد: هنوز done می‌ماند
        assert st.sync_missions(sat + _dt.timedelta(days=1)) is False and wm.done
        # هفته بعد: با زنجیره ادامه می‌دهد
        nxt_sat = sat + _dt.timedelta(days=7)
        assert st.toggle_mission(wm, nxt_sat) is True
        assert wm.done and wm.streak == 2 and wm.last_done == nxt_sat.isoformat()
        # دو هفته غیبت → قطع زنجیره
        far_sat = nxt_sat + _dt.timedelta(days=14)
        assert st.sync_missions(far_sat) is True and wm.streak == 0 and not wm.done
        assert st.toggle_mission(wm, far_sat) is True and wm.streak == 1 and wm.best_streak == 2

        # ماهانه شمسی: آذر ۳۰ (۲۰۲۶-۱۲-۲۱) → دی ۴ (۲۰۲۶-۱۲-۲۵) پیوسته
        mm = models.Mission(title="ماهانه", repeat=models.REPEAT_MONTHLY)
        st.missions.append(mm)
        azar = _dt.date(2026, 12, 21)
        dey = _dt.date(2026, 12, 25)
        assert models.mission_period_key(models.REPEAT_MONTHLY, azar) == (1405, 9)
        assert models.mission_period_key(models.REPEAT_MONTHLY, dey) == (1405, 10)
        assert st.toggle_mission(mm, azar) is True and mm.streak == 1
        assert st.toggle_mission(mm, dey) is True
        assert mm.done and mm.streak == 2 and mm.last_done == dey.isoformat()
        # بهمن ۱۲ (۲۰۲۷-۰۲-۰۱) ماه بعد → پیوسته ۳
        bahman = _dt.date(2027, 2, 1)
        assert models.mission_period_key(models.REPEAT_MONTHLY, bahman) == (1405, 11)
        assert st.toggle_mission(mm, bahman) is True and mm.streak == 3 and mm.best_streak == 3
        # خرداد ۱۴۰۶ (چند ماه بعد) → گسسته و صفر
        jump = _dt.date(2027, 5, 10)
        assert models.mission_period_key(models.REPEAT_MONTHLY, jump)[0] == 1406
        assert st.sync_missions(jump) is True and mm.streak == 0 and not mm.done
        assert mm.best_streak == 3
        assert st.toggle_mission(mm, jump) is True and mm.streak == 1 and mm.best_streak == 3

        # ماموریت بدون تاریخ انجام (داده قدیمی) نباید done بماند
        legacy = models.Mission(title="قدیمی", done=True, streak=3)
        st.missions.append(legacy)
        assert st.sync_missions(jump) is True
        assert not legacy.done and legacy.streak == 0
        print("  missions sync/streak OK")


def test_deadline_import_dedupe():
    """ایمپورت ددلاین: جلوگیری از تکراری، منبع امن و دیدِ همه انواع."""
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        path = os.path.join(tmp, "my_deadlines.json")
        items = [
            {"title": "آزمون آیلتس", "date": "2026-12-01"},
            {"activity": "مصاحبه سفارت", "deadline": "۱۴۰۵/۰۸/۲۰"},
            {"title": "بدون تاریخ"},
        ]

        def write(items_):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(items_, f, ensure_ascii=False)

        write(items)
        assert st.import_deadlines_file(path) == 2
        source = os.path.splitext(os.path.basename(path))[0]
        assert st.deadlines[0].source == source and st.deadlines[0].kind == "file"
        assert st.deadlines[1].title == "مصاحبه سفارت" and st.deadlines[1].date == _dt.date(2026, 11, 11)
        assert source in st.deadline_sources()

        # ایمپورت مجدد همان فایل چیز جدیدی اضافه نمی‌کند
        try:
            st.import_deadlines_file(path)
            assert False, "ایمپورت تکراری نباید موفق باشد"
        except ValueError:
            pass
        assert len(st.deadlines) == 2

        # افزودن یک مورد جدید → فقط همان اضافه می‌شود
        items.append({"title": "پرداخت شهریه", "deadline": "2027-01-15",
                      "category": "دانشگاه", "notes": "نیم‌سال"})
        write(items)
        assert st.import_deadlines_file(path) == 1
        assert len(st.deadlines) == 3
        last = st.deadlines[-1]
        assert last.title == "پرداخت شهریه" and last.category == "دانشگاه" and last.notes == "نیم‌سال"
        assert last.date == _dt.date(2027, 1, 15)

        # نام فایل نباید با منابع سیستمی تداخل کند
        for weird in ("همه.json", "دستی.json", "تسک‌های رودمپ.json"):
            assert store.Store.deadline_source_for(os.path.join(tmp, weird)) != \
                os.path.splitext(weird)[0]

        # ترکیب با ددلاین تسک‌ها
        rm = models.Roadmap(name="رودمپ تست", phases=[models.Phase(name="فاز تست", tasks=[
            models.Task(activity="تسک دارای ددلاین", phase="فاز تست",
                        deadline=_dt.date(2026, 12, 10),
                        status=models.STATUS_DONE)])])
        st.roadmaps.append(rm)
        all_d = st.all_deadlines()
        kinds = {d["kind"] for d in all_d}
        assert kinds == {"file", "task"}, kinds
        task_d = next(d for d in all_d if d["kind"] == "task")
        assert task_d["source"] == "رودمپ تست" and task_d["category"] == "فاز تست"
        assert task_d["done"] is True and task_d["obj"] is rm.phases[0].tasks[0]
        assert "تسک‌های رودمپ" in st.deadline_sources()
        print("  deadline import/dedupe OK")


def test_roundtrip_extra_fields():
    """حفظ فیلدهای جدید/وضعیت‌ها در ذخیره و بارگذاری مجدد."""
    today = _dt.date.today()
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        rm = models.Roadmap(name="ر")
        st.add_roadmap(rm)
        task = models.Task(activity="اتصال", phase="ف", status=models.STATUS_IN_PROGRESS,
                           progress_pct=45)
        rm.phases.append(models.Phase(name="ف", tasks=[task]))
        st.study_logs.append(models.StudyLog(
            date=today, minutes=35, topic="موضوع", category="🗣 زبان", roadmap_id=rm.id,
            task_activity="اتصال", source="pomodoro", notes="نکته مطالعه"))
        st.planned.append(models.PlannedActivity(
            date=today, title="فعالیت", time="9:5", duration_min=40, category="📚 درس",
            roadmap_id=rm.id, task_activity="اتصال", notes="یادداشت", done=True))
        st.goals.append(models.Goal(
            title="هدف", target_date=today + _dt.timedelta(days=10), progress_pct=60,
            roadmap_id=rm.id, notes="یادداشت هدف", category="تحصیلی", done=True))
        st.deadlines.append(models.Deadline(
            title="ددلاین", date=today, source="myfile", kind="file",
            category="🎓 تحصیلی", notes="یادداشت ددلاین", done=True))
        st.achievements.append(models.Achievement(
            title="دستاورد", date=today, category="🏆 مسابقه", notes="توضیح"))
        st.save()
        st2 = store.Store(tmp)
        t2 = st2.roadmaps[0].all_tasks()[0]
        assert (t2.id, t2.status, t2.progress_pct) == (task.id, models.STATUS_IN_PROGRESS, 45)
        s = st2.study_logs[0]
        assert (s.roadmap_id, s.task_activity, s.source, s.topic, s.category, s.notes, s.date) == (
            rm.id, "اتصال", "pomodoro", "موضوع", "🗣 زبان", "نکته مطالعه", today)
        p = st2.planned[0]
        assert p.time == "09:05" and p.done is True and p.roadmap_id == rm.id
        assert p.task_activity == "اتصال" and p.notes == "یادداشت" and p.duration_min == 40
        g = st2.goals[0]
        assert g.done is True and g.roadmap_id == rm.id and g.progress_pct == 60
        assert g.category == "تحصیلی" and g.notes == "یادداشت هدف"
        assert g.target_date == today + _dt.timedelta(days=10)
        d = st2.deadlines[0]
        assert d.done is True and d.source == "myfile" and d.kind == "file"
        assert d.category == "🎓 تحصیلی" and d.notes == "یادداشت ددلاین"
        a = st2.achievements[0]
        assert a.category == "🏆 مسابقه" and a.notes == "توضیح" and a.date == today
        print("  roundtrip extra fields OK")


def test_time_and_leap():
    """نرمال‌سازی ساعت و سال کبیسه/اسفند ۳۰."""
    assert jalali.normalize_time(None) == ""
    assert jalali.normalize_time("") == ""
    assert jalali.normalize_time("9:5") == "09:05"
    assert jalali.normalize_time("۰۹:۳۰") == "09:30"
    assert jalali.normalize_time("23:59") == "23:59"
    for bad in ("24:00", "12:60", "abc", "9", "-1:00", "12:3:4"):
        assert jalali.normalize_time(bad) is None, bad

    assert jalali.is_jalali_leap(1403) and not jalali.is_jalali_leap(1404)
    assert jalali.jalali_month_days(1403, 12) == 30
    assert jalali.jalali_month_days(1404, 12) == 29
    leap_day = jalali.parse_deadline("۱۴۰۳/۱۲/۳۰")
    assert leap_day == _dt.date(2025, 3, 20)
    assert jalali.date_to_jalali(leap_day) == (1403, 12, 30)
    assert jalali.parse_deadline("1404/12/30") is None
    assert jalali.parse_deadline("1404/12/29") is not None
    # رفت‌وبرگشت همه ماه‌ها در سال کبیسه و عادی
    for jy in (1403, 1404):
        for jm in range(1, 13):
            last = jalali.jalali_month_days(jy, jm)
            g = jalali.jalali_to_date(jy, jm, last)
            assert jalali.date_to_jalali(g) == (jy, jm, last), (jy, jm)
    print("  time/leap OK")


def test_monthly_plan_model():
    """پلنر ماهانه: نرمال‌سازی مدل، ذخیره/بازیابی استور و سازگاری با داده قدیمی."""
    plan = models.MonthlyPlan(
        jy=1405, jm=10, priorities=["الف", "ب", "ج"],
        marks={"0:1", "9:31", "10:1", "x", "1:32", "0:1"},
        habits=[{"label": "ورزش", "done": True}, {"label": "مطالعه"}],
        notes="یادداشت")
    assert plan.key() == "1405-10"
    assert models.MonthlyPlan.key_for(1404, 8) == "1404-08"
    assert len(plan.priorities) == models.MONTHLY_ROWS and plan.priorities[0] == "الف"
    assert plan.priorities[3:] == [""] * (models.MONTHLY_ROWS - 3)
    assert plan.marks == {"0:1", "9:31"}
    assert len(plan.habits) == models.MONTHLY_HABITS
    assert plan.habits[0].done is True and plan.habits[0].label == "ورزش"
    assert plan.habits[1].label == "مطالعه" and plan.habits[1].done is False
    assert plan.is_marked(0, 1) and plan.is_marked(9, 31)
    assert not plan.toggle_mark(10, 1) and not plan.toggle_mark(0, 32)
    assert plan.toggle_mark(2, 5) is True and plan.is_marked(2, 5)
    assert plan.toggle_mark(2, 5) is False and not plan.is_marked(2, 5)
    data = plan.to_dict()
    assert data["marks"] == ["0:1", "9:31"]
    back = models.MonthlyPlan.from_dict(data)
    assert back.key() == plan.key() and back.priorities == plan.priorities
    assert back.marks == plan.marks and back.notes == plan.notes
    assert [(h.label, h.done) for h in back.habits] == [(h.label, h.done) for h in plan.habits]
    # ورودی خراب/ناقص نباید کرش کند و طول‌ها نرمال می‌شوند
    bad = models.MonthlyPlan.from_dict({"jy": "1405", "jm": 99, "priorities": None,
                                        "marks": None, "habits": "bad", "notes": None})
    assert bad.jm == 12 and bad.jy == 1405 and bad.marks == set() and bad.notes == ""
    assert len(bad.priorities) == 10 and len(bad.habits) == 10

    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        fresh = st.monthly_plan_for(1405, 10)  # نسخه خالی، هنوز در استور ثبت نشده
        assert fresh.priorities == [""] * 10 and "1405-10" not in st.monthly_plans
        fresh.priorities[0] = "پایان پروژه"
        fresh.toggle_mark(0, 5)
        fresh.habits[2].label = "ورزش"
        fresh.habits[2].done = True
        fresh.notes = "خط اول\nخط دوم"
        st.set_monthly_plan(fresh)
        st.set_monthly_plan(models.MonthlyPlan(jy=1405, jm=9, notes="ماه قبل"))
        st.save()
        with open(st.path, encoding="utf-8") as f:
            raw = json.load(f)
        assert len(raw["monthly_plans"]) == 2
        st2 = store.Store(tmp)
        loaded = st2.monthly_plans["1405-10"]
        assert loaded.priorities[0] == "پایان پروژه"
        assert loaded.is_marked(0, 5) and loaded.habits[2].done is True
        assert loaded.notes == "خط اول\nخط دوم"
        assert st2.monthly_plan_for(1405, 9).notes == "ماه قبل"
        assert st2.monthly_plan_for(1405, 11).notes == ""  # ماه بدون پلن
        # ریست کل داده‌ها پلنر ماهانه را هم پاک می‌کند
        st2.reset_all()
        assert st2.monthly_plans == {}

        # سازگاری با استور قدیمی بدون کلید monthly_plans
        legacy_dir = os.path.join(tmp, "legacy")
        os.makedirs(legacy_dir, exist_ok=True)
        legacy_path = os.path.join(legacy_dir, "planner_store.json")
        with open(legacy_path, "w", encoding="utf-8") as f:
            json.dump({"version": 2, "planned": []}, f)
        legacy = store.Store(legacy_dir)
        assert legacy.monthly_plans == {}
        legacy_plan = legacy.monthly_plan_for(1404, 12)
        assert legacy_plan.key() == "1404-12" and len(legacy_plan.habits) == 10
        legacy_plan.notes = "یادداشت قدیمی"
        legacy.set_monthly_plan(legacy_plan)
        legacy.save()
        with open(legacy_path, encoding="utf-8") as f:
            raw_legacy = json.load(f)
        assert raw_legacy["monthly_plans"][0]["notes"] == "یادداشت قدیمی"
        assert raw_legacy["planned"] == []
    print("  monthly plan model OK")


def test_monthly_plan_extra_rows():
    """ردیف‌های اضافه در کارها و اولویت‌ها: افزودن، حذف با جابه‌جایی علامت‌ها، سقف و ذخیره."""
    plan = models.MonthlyPlan(jy=1405, jm=11)
    assert plan.rows == models.MONTHLY_ROWS == 10
    assert len(plan.priorities) == 10
    # افزودن ۳ ردیف جدید
    assert plan.add_priority("یازدهم") == 10
    assert plan.add_priority("دوازدهم") == 11
    assert plan.add_priority() == 12
    assert plan.rows == 13 and len(plan.priorities) == 13
    assert plan.priorities[10:] == ["یازدهم", "دوازدهم", ""]
    # علامت‌گذاری در ردیف‌های اضافه
    assert plan.toggle_mark(10, 3) is True and plan.is_marked(10, 3)
    assert plan.toggle_mark(11, 4) is True and plan.is_marked(11, 4)
    assert plan.toggle_mark(12, 31) is True and plan.is_marked(12, 31)
    assert plan.toggle_mark(13, 1) is False  # ردیف ناموجود
    assert plan.toggle_mark(0, 10) is True
    assert plan.toggle_mark(10, 32) is False  # روز نامعتبر

    # round-trip: ردیف‌ها و علامت‌های اضافه حفظ می‌شوند
    data = plan.to_dict()
    assert len(data["priorities"]) == 13
    assert {"10:3", "11:4", "12:31"} <= set(data["marks"])
    back = models.MonthlyPlan.from_dict(data)
    assert back.rows == 13 and back.priorities == plan.priorities and back.marks == plan.marks

    # حذف ردیف‌های پایه ممنوع؛ حذف ردیف ۱۱ → علامت‌های ردیف‌های بعدی یک واحد بالا می‌آیند
    assert plan.can_remove_priority(9) is False and plan.remove_priority(9) is False
    assert plan.remove_priority(0) is False and plan.rows == 13
    assert plan.can_remove_priority(10) is True
    assert plan.remove_priority(10) is True
    assert plan.rows == 12
    assert plan.priorities[10:] == ["دوازدهم", ""]
    assert not plan.is_marked(10, 3)  # علامت ردیف حذف‌شده پاک شد
    assert plan.is_marked(10, 4) and plan.is_marked(11, 31)  # جابه‌جایی ردیف‌ها
    assert plan.is_marked(0, 10) and not plan.is_marked(11, 4)
    assert not plan.is_marked(12, 31)
    # حذف ردیف آخر
    assert plan.remove_priority(11) is True and plan.rows == 11
    assert plan.remove_priority(10) is True and plan.rows == 10
    assert plan.remove_priority(10) is False and plan.rows == 10

    # سقف ردیف‌ها
    capped = models.MonthlyPlan(jy=1405, jm=12)
    while capped.add_priority() is not None:
        pass
    assert capped.rows == models.MONTHLY_MAX_ROWS
    assert len(capped.priorities) == models.MONTHLY_MAX_ROWS
    assert capped.add_priority("اضافه") is None
    # ورودی با ردیف بیش از سقف در from_dict برش می‌خورد و علامت‌های بیرون سقف دور ریخته می‌شوند
    many = models.MonthlyPlan.from_dict({
        "jy": 1405, "jm": 12,
        "priorities": [f"مورد {i}" for i in range(models.MONTHLY_MAX_ROWS + 5)],
        "marks": [f"{models.MONTHLY_MAX_ROWS}:1", f"{models.MONTHLY_MAX_ROWS - 1}:31"],
    })
    assert many.rows == models.MONTHLY_MAX_ROWS
    assert many.priorities[-1] == f"مورد {models.MONTHLY_MAX_ROWS - 1}"
    assert many.marks == {f"{models.MONTHLY_MAX_ROWS - 1}:31"}
    # رشته بودن priorities/marks/habits نباید به لیست حروف تبدیل شود
    weird = models.MonthlyPlan.from_dict({"jy": 1405, "jm": 1, "priorities": "سلام",
                                          "marks": "0:1", "habits": "بد"})
    assert weird.rows == models.MONTHLY_ROWS and weird.marks == set()
    assert len(weird.habits) == models.MONTHLY_HABITS
    assert all(p == "" for p in weird.priorities)

    # ذخیره/بازیابی استور با ردیف‌های اضافه
    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        p = st.monthly_plan_for(1405, 11)
        p.priorities[0] = "پایه"
        p.add_priority("ردیف یازدهم")
        p.add_priority("ردیف دوازدهم")
        p.toggle_mark(11, 7)
        st.set_monthly_plan(p)
        st.save()
        st2 = store.Store(tmp)
        loaded = st2.monthly_plans["1405-11"]
        assert loaded.rows == 12
        assert loaded.priorities[0] == "پایه"
        assert loaded.priorities[10:] == ["ردیف یازدهم", "ردیف دوازدهم"]
        assert loaded.is_marked(11, 7)
    print("  monthly plan extra rows OK")


def test_daily_plan_model():
    """پلنر روزانه: اهداف/اولویت/حال‌وهوا/آب/کارها/زمان‌بندی/یادداشت/مرور و ذخیره در استور."""
    day = _dt.date(2026, 12, 29)
    plan = models.DailyPlan(
        date=day,
        goals=["هدف ۱", "هدف ۲", "هدف ۳", "اضافه"],
        priorities=[True, False, True, True],
        mood=4,
        water=99,
        todos=[{"text": "کار اول", "done": True}, models.DailyTodo("کار دوم")],
        schedule=["جلسه ۹", "", "", "ورزش"],
        notes="یادداشت روزانه",
        review=[True, False, True, True],
    )
    assert plan.key() == "2026-12-29" == models.DailyPlan.key_for(day)
    assert plan.goals == ["هدف ۱", "هدف ۲", "هدف ۳"]
    assert plan.priorities == [True, False, True]
    assert plan.mood == 4 and plan.water == models.DAILY_WATER_MAX
    assert len(plan.todos) == models.DAILY_TODO_ROWS
    assert plan.todos[0].text == "کار اول" and plan.todos[0].done is True
    assert plan.todos[1].text == "کار دوم" and plan.todos[1].done is False
    assert len(plan.schedule) == models.DAILY_SCHEDULE_SLOTS == 17
    assert plan.schedule[0] == "جلسه ۹" and plan.schedule[3] == "ورزش"
    assert plan.review == [True, False, True]

    data = plan.to_dict()
    assert data["date"] == "2026-12-29"
    assert len(data["todos"]) == models.DAILY_TODO_ROWS
    assert len(data["schedule"]) == 17 and data["mood"] == 4
    back = models.DailyPlan.from_dict(data)
    assert back.key() == plan.key() and back.goals == plan.goals
    assert back.priorities == plan.priorities and back.mood == plan.mood
    assert back.water == plan.water and back.notes == plan.notes
    assert [(t.text, t.done) for t in back.todos] == [(t.text, t.done) for t in plan.todos]
    assert back.schedule == plan.schedule and back.review == plan.review

    # ورودی خراب/ناقص نباید کرش کند و طول‌ها/مقادیر نرمال می‌شوند
    bad = models.DailyPlan.from_dict({
        "date": "نامعتبر", "goals": "سلام", "priorities": None, "mood": 99,
        "water": -5, "todos": "بد", "schedule": "بد", "review": "بد", "notes": None})
    assert bad.goals == [""] * models.DAILY_GOALS
    assert bad.priorities == [False, False, False] and bad.mood == -1 and bad.water == 0
    assert len(bad.todos) == models.DAILY_TODO_ROWS and len(bad.schedule) == 17
    assert bad.review == [False, False, False] and bad.notes == ""
    weird = models.DailyPlan.from_dict({"date": day.isoformat(), "mood": "خوب"})
    assert weird.mood == -1 and weird.goals == [""] * 3

    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        fresh = st.daily_plan_for(day)  # نسخه خالی، هنوز در استور ثبت نشده
        assert fresh.key() == plan.key() and plan.key() not in st.daily_plans
        fresh.goals[0] = "هدف ذخیره‌شده"
        fresh.priorities[1] = True
        fresh.mood = 2
        fresh.water = 3
        fresh.todos[2] = models.DailyTodo("خرید", True)
        fresh.schedule[5] = "مطالعه"
        fresh.notes = "خط اول\nخط دوم"
        fresh.review[0] = True
        st.set_daily_plan(fresh)
        other_day = day + _dt.timedelta(days=1)
        st.set_daily_plan(models.DailyPlan(date=other_day, goals=["فردا"]))
        st.save()
        with open(st.path, encoding="utf-8") as f:
            raw = json.load(f)
        assert len(raw["daily_plans"]) == 2
        assert [p["date"] for p in raw["daily_plans"]] == sorted(
            [day.isoformat(), other_day.isoformat()])
        saved = next(p for p in raw["daily_plans"] if p["date"] == day.isoformat())
        assert saved["goals"][0] == "هدف ذخیره‌شده" and saved["mood"] == 2
        assert saved["todos"][2] == {"text": "خرید", "done": True}
        assert saved["schedule"][5] == "مطالعه" and saved["notes"] == "خط اول\nخط دوم"

        st2 = store.Store(tmp)
        loaded = st2.daily_plan_for(day)
        assert loaded.goals[0] == "هدف ذخیره‌شده" and loaded.priorities[1] is True
        assert loaded.mood == 2 and loaded.water == 3
        assert loaded.todos[2].done is True and loaded.schedule[5] == "مطالعه"
        assert loaded.notes == "خط اول\nخط دوم" and loaded.review[0] is True
        assert st2.daily_plan_for(other_day).goals == ["فردا", "", ""]
        assert st2.daily_plan_for(day + _dt.timedelta(days=2)).goals == ["", "", ""]

        st2.reset_all()
        assert st2.daily_plans == {}

        # سازگاری با استور قدیمی بدون کلید daily_plans
        legacy_dir = os.path.join(tmp, "legacy_daily")
        os.makedirs(legacy_dir, exist_ok=True)
        legacy_path = os.path.join(legacy_dir, "planner_store.json")
        with open(legacy_path, "w", encoding="utf-8") as f:
            json.dump({"version": 2, "planned": []}, f)
        legacy = store.Store(legacy_dir)
        assert legacy.daily_plans == {}
        legacy_plan = legacy.daily_plan_for(day)
        legacy_plan.notes = "یادداشت قدیمی"
        legacy.set_daily_plan(legacy_plan)
        legacy.save()
        with open(legacy_path, encoding="utf-8") as f:
            raw_legacy = json.load(f)
        assert raw_legacy["daily_plans"][0]["notes"] == "یادداشت قدیمی"
        assert raw_legacy["planned"] == []
    print("  daily plan model OK")


def test_themes_core():
    """تم‌های رنگ: حداقل ۴ پالت متمایز، سازگاری مقدار قدیمی dark، ذخیره در استور."""
    names = theme.theme_names()
    assert len(names) >= 4 and len(set(names)) == len(names), names
    assert theme.DEFAULT_THEME in names
    assert theme.resolve_theme("dark") == theme.DEFAULT_THEME
    assert theme.resolve_theme("نامعتبر") == theme.DEFAULT_THEME
    accents = {theme.THEMES[n]["tokens"]["ACCENT"] for n in names}
    assert len(accents) == len(names)
    monthly_teals = {theme.THEMES[n]["monthly"]["TEAL"] for n in names}
    assert len(monthly_teals) == len(names)
    daily_accents = {theme.daily_palette(n)["ACCENT"] for n in names}
    daily_bgs = {theme.daily_palette(n)["BG"] for n in names}
    assert len(daily_accents) == len(names) and len(daily_bgs) == len(names)
    probe = theme.daily_palette(names[0])
    probe["ACCENT"] = "#000000"  # کپی باشد؛ تغییرش نباید روی پالت اصلی اثر بگذارد
    assert theme.daily_palette(names[0])["ACCENT"] != "#000000"

    original = theme.current_theme()
    try:
        for name in names:
            assert theme.set_theme(name) == name
            assert theme.current_theme() == name
            token = theme.THEMES[name]["tokens"]
            assert theme.ACCENT == token["ACCENT"]
            assert theme.BG == token["BG"]
            assert theme.monthly_palette()["TEAL"] == theme.THEMES[name]["monthly"]["TEAL"]
            daily = theme.daily_palette()
            assert daily["ACCENT"] == token["ACCENT"] and daily["BG"] == token["BG"]
            assert daily["TEXT"] == token["TEXT"] and daily["TEXT_DIM"] == token["TEXT_DIM"]
            qss = theme.stylesheet()
            assert token["ACCENT"] in qss and token["BG"] in qss
            assert token["BG_CARD"] in qss
    finally:
        theme.set_theme(original)

    with tempfile.TemporaryDirectory() as tmp:
        st = store.Store(tmp)
        assert st.settings["theme"] == theme.DEFAULT_THEME
        st.settings["theme"] = "ocean"
        st.save()
        assert store.Store(tmp).settings["theme"] == "ocean"
    print("  themes core OK:", "، ".join(theme.theme_label(n) for n in names))


def test_reports_core():
    """گزارش HTML/CSV: بدون رودمپ/ددلاین، ارقام فارسی، وضعیت دروس."""
    with tempfile.TemporaryDirectory() as tmp:
        empty = store.Store(tmp)
        p_empty = os.path.join(tmp, "empty.html")
        reports.export_html_report(empty, p_empty)
        html_empty = open(p_empty, encoding="utf-8").read()
        assert "رودمپی ثبت نشده است" in html_empty
        assert "ددلاینی در پیش نیست" in html_empty
        assert "درسی ثبت نشده" in html_empty
        # رودمپ بدون تسک → پیام خالی بودن جدول تسک‌ها
        empty_rm = store.Store(tmp)
        empty_rm.add_roadmap(models.Roadmap(name="خالی"))
        p_empty_rm = os.path.join(tmp, "empty_rm.html")
        reports.export_html_report(empty_rm, p_empty_rm)
        assert "تسکی ثبت نشده" in open(p_empty_rm, encoding="utf-8").read()

        st = store.Store(tmp)
        rm = models.Roadmap(name="رودمپ تست", kind="education", icon="🤖")
        phase = models.Phase(name="فاز اول", tasks=[
            models.Task(activity="تسک انجام", phase="فاز اول", status="Done"),
            models.Task(activity="تسک جاری", phase="فاز اول", status="In Progress",
                        progress_pct=40,
                        deadline=_dt.date.today() + _dt.timedelta(days=2)),
            models.Task(activity="تسک شروع‌نشده", phase="فاز اول", status="Not Done"),
        ])
        rm.phases.append(phase)
        st.add_roadmap(rm)
        st.university.semesters.append(models.Semester(name="ترم ۱", courses=[
            models.Course("درس قبول", 3, 18.0),
            models.Course("درس افتاده", 3, 6.0),
            models.Course("بدون نمره", 2, None),
        ]))
        st.goals.append(models.Goal(title="هدف تست", progress_pct=30, done=True,
                                    target_date=_dt.date.today() + _dt.timedelta(days=5)))
        st.achievements.append(models.Achievement(
            title="دستاورد تست", date=_dt.date.today(), category="🏆"))

        rm2 = models.Roadmap(name="رودمپ غیرفعال", phases=[models.Phase(name="فاز پنهان", tasks=[
            models.Task(activity="تسک مخفی", phase="فاز پنهان")])])
        st.add_roadmap(rm2)  # رودمپ فعال همان اولی می‌ماند

        p = os.path.join(tmp, "full.html")
        reports.export_html_report(st, p)
        txt = open(p, encoding="utf-8").read()
        for needle in ("رودمپ تست", "تسک جاری", "تسک انجام", "انجام شد", "در حال انجام",
                       "شروع نشده", "گذرانده", "مردود", "جاری", "هدف تست",
                       "دستاورد تست", "هدف تست", "۱۲٫۰۰"):
            assert needle in txt, needle
        # فقط رودمپ فعال در بخش رودمپ/تسک‌ها می‌آید
        assert "رودمپ غیرفعال" not in txt and "تسک مخفی" not in txt
        assert "معدل ۱۲٫۰۰" in txt or "۱۲٫۰۰" in txt
        assert "امروز" in txt or "روز دیگر" in txt  # ددلاین نزدیک ۲ روز دیگر

        # محتوای گزارش PDF هم از همان داده‌ها ساخته می‌شود (HTML چاپی برای QTextDocument)
        pdf_html = reports._pdf_report_html(st, "#1f8a8a", "#17243a", "Tahoma")
        for needle in ("گزارش پلنر حرفه‌ای", "رودمپ تست", "تسک جاری", "تسک انجام",
                       "انجام شد", "در حال انجام", "شروع نشده", "گذرانده", "مردود",
                       "جاری", "هدف تست", "دستاورد تست", "۱۲٫۰۰"):
            assert needle in pdf_html, needle
        assert "رودمپ غیرفعال" not in pdf_html and "تسک مخفی" not in pdf_html
        empty_pdf_html = reports._pdf_report_html(empty, "#1f8a8a", "#17243a", "Tahoma")
        for needle in ("گزارش پلنر حرفه‌ای", "رودمپی ثبت نشده است",
                       "ددلاینی در پیش نیست", "درسی ثبت نشده"):
            assert needle in empty_pdf_html, needle
        empty_rm_pdf_html = reports._pdf_report_html(empty_rm, "#1f8a8a", "#17243a", "Tahoma")
        assert "تسکی ثبت نشده" in empty_rm_pdf_html

        csv_path = os.path.join(tmp, "tasks.csv")
        reports.export_tasks_csv(st, csv_path)
        csv_txt = open(csv_path, encoding="utf-8-sig").read()
        for needle in ("تسک انجام", "تسک جاری", "تسک شروع‌نشده", "در حال انجام", "فاز اول"):
            assert needle in csv_txt, needle
        assert "رودمپ غیرفعال" in csv_txt  # CSV همه رودمپ‌ها را دارد

        uni_csv = os.path.join(tmp, "uni.csv")
        reports.export_university_csv(st, uni_csv)
        u = open(uni_csv, encoding="utf-8-sig").read()
        for needle in ("درس قبول", "درس افتاده", "بدون نمره", "گذرانده", "مردود", "جاری"):
            assert needle in u, needle
        print("  reports core OK")


if __name__ == "__main__":
    print("test_jalali:")
    test_jalali()
    print("test_import_all_formats:")
    test_import_all_formats()
    print("test_planned:")
    test_planned()
    print("test_deadlines:")
    test_deadlines()
    print("test_study_logs:")
    test_study_logs()
    print("test_jalali_parse:")
    test_jalali_parse()
    print("test_stats:")
    test_stats()
    print("test_status_and_task_rules:")
    test_status_and_task_rules()
    print("test_university_gpa_rules:")
    test_university_gpa_rules()
    print("test_missions_sync_and_streaks:")
    test_missions_sync_and_streaks()
    print("test_deadline_import_dedupe:")
    test_deadline_import_dedupe()
    print("test_roundtrip_extra_fields:")
    test_roundtrip_extra_fields()
    print("test_time_and_leap:")
    test_time_and_leap()
    print("test_daily_plan_model:")
    test_daily_plan_model()
    print("test_monthly_plan_model:")
    test_monthly_plan_model()
    print("test_monthly_plan_extra_rows:")
    test_monthly_plan_extra_rows()
    print("test_reports_core:")
    test_reports_core()
    print("test_themes_core:")
    test_themes_core()
    print("\nALL CORE TESTS PASSED ✅")
