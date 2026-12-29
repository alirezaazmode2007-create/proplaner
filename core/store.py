"""استور مرکزی داده — خواندن/نوشتن اتمیک، ایمپورت سه فرمت جیسون، بکاپ خودکار."""
from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import tempfile

from . import jalali, models

STORE_VERSION = 2

DEFAULT_STORE: dict = {
    "version": STORE_VERSION,
    "roadmaps": [],
    "university": {"semesters": []},
    "goals": [],
    "missions": [],
    "achievements": [],
    "deadlines": [],
    "study_logs": [],
    "planned": [],
    "monthly_plans": [],
    "daily_plans": [],
    "settings": {
        "active_roadmap_id": "",
        "theme": "violet",
        "pomodoro_work": 25,
        "pomodoro_break": 5,
        "daily_goal_minutes": 120,
        "last_backup_date": "",
    },
}

STORE_FILENAME = "planner_store.json"


class Store:
    """استور مرکزی؛ همه بخش‌های اپ از همین‌جا داده می‌خوانند."""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.path = os.path.join(data_dir, STORE_FILENAME)
        self.backup_dir = os.path.join(data_dir, "backups")
        os.makedirs(self.backup_dir, exist_ok=True)
        self.first_run = not os.path.exists(self.path)

        self.roadmaps: list[models.Roadmap] = []
        self.university = models.University()
        self.goals: list[models.Goal] = []
        self.missions: list[models.Mission] = []
        self.achievements: list[models.Achievement] = []
        self.deadlines: list[models.Deadline] = []
        self.study_logs: list[models.StudyLog] = []
        self.planned: list[models.PlannedActivity] = []
        self.monthly_plans: dict[str, models.MonthlyPlan] = {}
        self.daily_plans: dict[str, models.DailyPlan] = {}
        self.settings: dict = {}

        self.load()

    # ------------------------------------------------------------ بارگذاری

    def load(self):
        self.monthly_plans = {}
        self.daily_plans = {}
        data = self._read_json(self.path)
        if not data:
            data = dict(DEFAULT_STORE)
            self.settings = dict(DEFAULT_STORE["settings"])
            return
        version = int(data.get("version") or 1)
        if version > STORE_VERSION:
            # نسخه جدیدتر؛ هرچه هست را می‌خوانیم
            pass

        self.roadmaps = [models.Roadmap.from_dict(r) for r in data.get("roadmaps", [])]
        self.university = models.University.from_dict(data.get("university", {}))
        self.goals = [models.Goal.from_dict(g) for g in data.get("goals", [])]
        self.missions = [models.Mission.from_dict(m) for m in data.get("missions", [])]
        self.achievements = [models.Achievement.from_dict(a) for a in data.get("achievements", [])]
        self.deadlines = [models.Deadline.from_dict(d) for d in data.get("deadlines", [])]
        self.study_logs = [models.StudyLog.from_dict(s) for s in data.get("study_logs", [])]
        self.planned = [models.PlannedActivity.from_dict(p) for p in data.get("planned", [])]
        monthly_raw = data.get("monthly_plans", [])
        for item in (monthly_raw if isinstance(monthly_raw, list) else []):
            if not isinstance(item, dict):
                continue
            plan = models.MonthlyPlan.from_dict(item)
            if plan.jy > 0:
                self.monthly_plans[plan.key()] = plan
        daily_raw = data.get("daily_plans", [])
        for item in (daily_raw if isinstance(daily_raw, list) else []):
            if not isinstance(item, dict) or not item.get("date"):
                continue
            daily = models.DailyPlan.from_dict(item)
            self.daily_plans[daily.key()] = daily
        self.settings = {**DEFAULT_STORE["settings"], **data.get("settings", {})}
        # ماموریت‌های دوره‌های گذشته باید در دوره جدید «انجام‌نشده» و در صورت
        # گسستن زنجیره، صفر شوند.
        self.sync_missions()

    def _read_json(self, path: str):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            return None

    # ------------------------------------------------------------ ذخیره

    def save(self):
        # بکاپ خودکار روزانه (قبل از ساخت داده جدید تا تاریخ آخرین بکاپ هم ذخیره شود)
        today = _dt.date.today().isoformat()
        if self.settings.get("last_backup_date") != today:
            self._daily_backup()
            self.settings["last_backup_date"] = today

        data = {
            "version": STORE_VERSION,
            "roadmaps": [r.to_dict() for r in self.roadmaps],
            "university": self.university.to_dict(),
            "goals": [g.to_dict() for g in self.goals],
            "missions": [m.to_dict() for m in self.missions],
            "achievements": [a.to_dict() for a in self.achievements],
            "deadlines": [d.to_dict() for d in self.deadlines],
            "study_logs": [s.to_dict() for s in self.study_logs],
            "planned": [p.to_dict() for p in self.planned],
            "monthly_plans": [p.to_dict() for p in
                              sorted(self.monthly_plans.values(), key=lambda p: (p.jy, p.jm))],
            "daily_plans": [p.to_dict() for p in
                            sorted(self.daily_plans.values(), key=lambda p: p.date)],
            "settings": self.settings,
        }
        self._atomic_write(self.path, data)

    def _atomic_write(self, path: str, data: dict):
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            shutil.move(tmp, path)
        except Exception:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    def _daily_backup(self):
        if os.path.exists(self.path):
            stamp = _dt.datetime.now().strftime("%Y%m%d")
            target = os.path.join(self.backup_dir, f"planner_store_{stamp}.json")
            if not os.path.exists(target):
                shutil.copy2(self.path, target)
            # نگه‌داشتن حداکثر ۳۰ بکاپ
            backups = sorted(f for f in os.listdir(self.backup_dir) if f.startswith("planner_store_"))
            while len(backups) > 30:
                os.remove(os.path.join(self.backup_dir, backups.pop(0)))

    def restore_backup(self, filename: str):
        """بازیابی از بکاپ (فقط نام فایل داخل backup_dir)."""
        safe = os.path.basename(filename)
        src = os.path.join(self.backup_dir, safe)
        if not os.path.exists(src):
            raise FileNotFoundError(src)
        data = self._read_json(src)
        if not isinstance(data, dict) or not data:
            raise ValueError("فایل بکاپ معتبر نیست")
        self._atomic_write(self.path, data)
        self.load()

    def list_backups(self) -> list[str]:
        if not os.path.isdir(self.backup_dir):
            return []
        return sorted(
            (f for f in os.listdir(self.backup_dir) if f.startswith("planner_store_")),
            reverse=True,
        )

    # ------------------------------------------------------------ رودمپ‌ها

    def active_roadmap(self) -> models.Roadmap | None:
        rid = self.settings.get("active_roadmap_id", "")
        return self.roadmap_by_id(rid) or (self.roadmaps[0] if self.roadmaps else None)

    def roadmap_by_id(self, rid: str) -> models.Roadmap | None:
        return next((r for r in self.roadmaps if r.id == rid), None)

    def set_active_roadmap(self, rid: str):
        self.settings["active_roadmap_id"] = rid

    def add_roadmap(self, roadmap: models.Roadmap) -> models.Roadmap:
        self.roadmaps.append(roadmap)
        if not self.settings.get("active_roadmap_id"):
            self.set_active_roadmap(roadmap.id)
        return roadmap

    def remove_roadmap(self, rid: str) -> bool:
        before = len(self.roadmaps)
        self.roadmaps = [r for r in self.roadmaps if r.id != rid]
        removed = len(self.roadmaps) < before
        if removed and self.settings.get("active_roadmap_id") == rid:
            self.settings["active_roadmap_id"] = self.roadmaps[0].id if self.roadmaps else ""
        return removed

    def duplicate_roadmap(self, rid: str) -> models.Roadmap | None:
        src = self.roadmap_by_id(rid)
        if not src:
            return None
        data = json.loads(json.dumps(src.to_dict(), ensure_ascii=False))
        data["id"] = ""
        base = f"{src.name} (کپی)"
        name = base
        n = 2
        while any(r.name == name for r in self.roadmaps):
            name = f"{src.name} (کپی {n})"
            n += 1
        data["name"] = name
        copy = models.Roadmap.from_dict(data)
        copy.id = models._uid()
        for p in copy.phases:
            for t in p.tasks:
                t.id = models._uid()
        return self.add_roadmap(copy)

    # ------------------------------------------------------------ ایمپورت

    def import_external_file(self, path: str, as_roadmap_name: str = "") -> dict:
        """ایمپورت یک فایل جیسون خارجی (هر سه فرمت شناخته می‌شوند).

        برمی‌گرداند: {"kind": ..., "detail": ...}
        """
        data = self._read_json(path)
        if data is None:
            raise ValueError(f"فایل خوانده نشد یا JSON معتبر نیست: {path}")
        if not data:
            raise ValueError("فایل خالی است")

        if self._is_university_format(data):
            self._import_university(data)
            return {"kind": "university", "detail": f"{len(self.university.semesters)} ترم"}
        if not isinstance(data, list):
            raise ValueError("فرمت فایل شناخته نشد — انتظار آرایه‌ای از رکوردها")

        kind = self._detect_task_format(data)
        name = as_roadmap_name or os.path.splitext(os.path.basename(path))[0]
        if kind == "migration":
            rm = self._import_migration_format(data, name)
        else:
            rm = self._import_ai_planner_format(data, name)
        return {"kind": kind, "detail": f"{name} ({len(rm.all_tasks())} تسک)"}

    @staticmethod
    def _is_university_format(data) -> bool:
        if not isinstance(data, list) or not data:
            return False
        first = data[0]
        return isinstance(first, dict) and "courses" in first and "name" in first

    @staticmethod
    def _detect_task_format(data: list) -> str:
        for item in data:
            if isinstance(item, dict):
                if "category" in item or "deadline" in item:
                    return "migration"
                if "activity" in item:
                    return "ai_planner"
        return "ai_planner"

    def _import_ai_planner_format(self, items: list, name: str) -> models.Roadmap:
        rm = models.Roadmap(name=name, kind="education", icon="🤖", color="#7c5cff")
        for item in items:
            if not isinstance(item, dict):
                continue
            task = models.Task.from_dict(item)
            if not task.activity.strip():
                continue
            phase_name = str(item.get("phase") or "بدون فاز")
            phase = rm.phase_by_name(phase_name)
            if phase is None:
                phase = rm.add_phase(phase_name)
            phase.tasks.append(task)
        if not rm.all_tasks():
            raise ValueError("هیچ تسک معتبری (با عنوان فعالیت) در فایل پیدا نشد")
        self.add_roadmap(rm)
        return rm

    def _import_migration_format(self, items: list, name: str) -> models.Roadmap:
        rm = models.Roadmap(name=name, kind="migration", icon="✈️", color="#f59e0b")
        for item in items:
            if not isinstance(item, dict):
                continue
            task = models.Task.from_dict(item)
            if not task.activity.strip():
                continue
            phase_name = str(item.get("phase") or "بدون فاز")
            phase = rm.phase_by_name(phase_name)
            if phase is None:
                phase = rm.add_phase(phase_name)
            phase.tasks.append(task)
        if not rm.all_tasks():
            raise ValueError("هیچ تسک معتبری (با عنوان فعالیت) در فایل پیدا نشد")
        self.add_roadmap(rm)
        return rm

    def _import_university(self, data: list):
        semesters = [models.Semester.from_dict(s) for s in data]
        # جایگزینی کامل (ایمپورت دانشگاه = تعریف کل وضعیت تحصیلی)
        self.university = models.University(semesters=semesters)

    def import_university_file(self, path: str) -> dict:
        """ایمپورت اختصاصی فایل دانشگاه (فرمت university_data.json)."""
        data = self._read_json(path)
        if data is None:
            raise ValueError(f"فایل خوانده نشد یا JSON معتبر نیست: {path}")
        if not self._is_university_format(data):
            raise ValueError("این فایل فرمت دانشگاه ندارد — انتظار آرایه‌ای از ترم‌ها با دروس")
        self._import_university(data)
        return {"kind": "university", "detail": f"{len(self.university.semesters)} ترم"}

    @staticmethod
    def deadline_source_for(path: str) -> str:
        """نام منبع ددلاین از نام فایل (بدون برخورد با منابع سیستمی)."""
        source = os.path.splitext(os.path.basename(path))[0]
        if source in ("همه", models.SOURCE_MANUAL, "تسک‌های رودمپ"):
            source = f"فایل {source}"
        return source

    def import_deadlines_file(self, path: str) -> int:
        """ایمپورت ددلاین از فایل جیسون.

        فرمت‌های پذیرفته‌شده:
        - آرایه: [{"title": ..., "date"/"deadline": ..., "category": ..., "notes": ...}]
        - رکوردهای مهاجرت با phase/activity: تسک‌های دارای ددلاین به‌صورت ددلاین اضافه می‌شوند
        برمی‌گرداند: تعداد ددلاین اضافه‌شده. منبع (نام فایل) ثبت می‌شود تا بین منابع سوییچ شود.
        """
        data = self._read_json(path)
        if not data:
            raise ValueError(f"فایل خوانده نشد یا خالی است: {path}")
        source = self.deadline_source_for(path)
        existing = {(d.title, d.date, d.source) for d in self.deadlines}
        added = 0
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or item.get("activity") or "").strip()
            raw_date = item.get("date") or item.get("deadline") or item.get("target_date")
            date = jalali.parse_deadline(raw_date)
            if not title or not date:
                continue
            key = (title, date, source)
            if key in existing:  # جلوگیری از ثبت تکراری در ایمپورت مجدد همان فایل
                continue
            existing.add(key)
            self.deadlines.append(models.Deadline(
                title=title,
                date=date,
                source=source,
                kind="file",
                category=str(item.get("category") or item.get("phase") or "").strip(),
                notes=str(item.get("notes") or "").strip(),
            ))
            added += 1
        if added == 0:
            raise ValueError("ددلاین جدیدی پیدا نشد (یا همه قبلاً ایمپورت شده‌اند یا عنوان/تاریخ معتبر ندارند)")
        return added

    # ------------------------------------------------------------ اکسپورت

    def export_roadmap(self, rid: str, path: str, compat: str | None = None) -> str:
        """اکسپورت رودمپ. اگر compat داده نشود از kind رودمپ تشخیص داده می‌شود."""
        rm = self.roadmap_by_id(rid)
        if not rm:
            raise ValueError("رودمپ یافت نشد")
        if compat is None:
            compat = "migration" if rm.kind == "migration" else "ai_planner"
        items = []
        for p in rm.phases:
            for t in p.tasks:
                t2 = models.Task(**vars(t))
                t2.phase = p.name
                items.append(t2.to_dict(compat=compat))
        self._atomic_write(path, items)
        return compat

    def export_university(self, path: str):
        """اکسپورت دانشگاه در فرمت اصلی university_data.json (آرایه ترم‌ها)."""
        self._atomic_write(path, [s.to_dict() for s in self.university.semesters])

    # ------------------------------------------------------------ برنامه روزانه

    def planned_for(self, day: _dt.date) -> list[models.PlannedActivity]:
        """فعالیت‌های یک روز، مرتب‌شده بر اساس ساعت."""
        items = [p for p in self.planned if p.date == day]
        items.sort(key=lambda p: (p.time or "99:99", p.title))
        return items

    def planned_in_month(self, year: int, month: int) -> dict[_dt.date, list[models.PlannedActivity]]:
        """فعالیت‌های یک ماه میلادی به تفکیک روز."""
        out: dict[_dt.date, list[models.PlannedActivity]] = {}
        for p in self.planned:
            if p.date.year == year and p.date.month == month:
                out.setdefault(p.date, []).append(p)
        return out

    def planned_in_month_range(self, start: _dt.date, end: _dt.date) -> dict[_dt.date, list[models.PlannedActivity]]:
        """فعالیت‌های بازه [start, end) به تفکیک روز — برای تقویم جلالی."""
        out: dict[_dt.date, list[models.PlannedActivity]] = {}
        for p in self.planned:
            if start <= p.date < end:
                out.setdefault(p.date, []).append(p)
        return out

    def add_planned(self, activity: models.PlannedActivity) -> models.PlannedActivity:
        self.planned.append(activity)
        return activity

    def remove_planned(self, pid: str) -> bool:
        before = len(self.planned)
        self.planned = [p for p in self.planned if p.id != pid]
        return len(self.planned) < before

    def planned_stats(self, day: _dt.date) -> dict:
        items = self.planned_for(day)
        done = sum(1 for p in items if p.done)
        minutes = sum(p.duration_min for p in items)
        return {"total": len(items), "done": done,
                "minutes": minutes, "progress": (done / len(items) * 100) if items else 0}

    # ------------------------------------------------------------ پلنر ماهانه

    def monthly_plan_for(self, jy: int, jm: int) -> models.MonthlyPlan:
        """پلنر ماه شمسی؛ اگر ذخیره نشده باشد یک نسخه خالی (بدون ثبت در استور) می‌سازد."""
        plan = self.monthly_plans.get(models.MonthlyPlan.key_for(jy, jm))
        return plan if plan is not None else models.MonthlyPlan(jy=jy, jm=jm)

    def set_monthly_plan(self, plan: models.MonthlyPlan) -> models.MonthlyPlan:
        self.monthly_plans[plan.key()] = plan
        return plan

    # ------------------------------------------------------------ پلنر روزانه

    def daily_plan_for(self, day: _dt.date) -> models.DailyPlan:
        """پلنر روز؛ اگر ذخیره نشده باشد یک نسخه خالی (بدون ثبت در استور) می‌سازد."""
        plan = self.daily_plans.get(models.DailyPlan.key_for(day))
        return plan if plan is not None else models.DailyPlan(date=day)

    def set_daily_plan(self, plan: models.DailyPlan) -> models.DailyPlan:
        self.daily_plans[plan.key()] = plan
        return plan

    # ------------------------------------------------------------ گزارش‌های محاسباتی

    def upcoming_deadlines(self, days: int = 30) -> list[tuple[models.Task, str, int]]:
        """تسک‌های دارای ددلاین نزدیک: (تسک، نام رودمپ، روز مانده)."""
        today = _dt.date.today()
        out = []
        for rm in self.roadmaps:
            for t in rm.all_tasks():
                if t.deadline and not t.is_done:
                    out.append((t, rm.name, (t.deadline - today).days))
        out.sort(key=lambda x: x[2])
        return [x for x in out if x[2] <= days]

    def study_minutes_on(self, day: _dt.date) -> int:
        return sum(s.minutes for s in self.study_logs if s.date == day)

    def study_minutes_since(self, since: _dt.date) -> int:
        return sum(s.minutes for s in self.study_logs if s.date >= since)

    def add_study_log(self, minutes: int, roadmap_id: str = "", task_activity: str = "",
                      topic: str = "", category: str = "", source: str = "pomodoro",
                      date: _dt.date | None = None, notes: str = ""):
        self.study_logs.append(models.StudyLog(
            date=date or _dt.date.today(), minutes=minutes,
            topic=topic, category=category,
            roadmap_id=roadmap_id, task_activity=task_activity, source=source,
            notes=notes,
        ))

    def study_stats(self, days: int = 7) -> dict:
        """آمار مطالعه: امروز، هفته، کل و روزهای فعال."""
        today = _dt.date.today()
        since = today - _dt.timedelta(days=days - 1)
        today_min = sum(s.minutes for s in self.study_logs if s.date == today)
        week_min = sum(s.minutes for s in self.study_logs if s.date >= since)
        total_min = sum(s.minutes for s in self.study_logs)
        active_days = len({s.date for s in self.study_logs})
        return {
            "today": today_min,
            "week": week_min,
            "total": total_min,
            "active_days": active_days,
            "sessions": len(self.study_logs),
        }

    def activity_heatmap(self, days: int = 30) -> dict[_dt.date, int]:
        """دقیقه مطالعه در N روز اخیر به تفکیک روز."""
        since = _dt.date.today() - _dt.timedelta(days=days - 1)
        out: dict[_dt.date, int] = {}
        for s in self.study_logs:
            if s.date >= since:
                out[s.date] = out.get(s.date, 0) + s.minutes
        return out

    def sync_missions(self, today: _dt.date | None = None) -> bool:
        """همگام‌سازی ماموریت‌ها با دوره جاری (روز/هفته/ماه).

        - ماموریت انجام‌شده در دوره قبل، برای دوره جدید «انجام‌نشده» می‌شود.
        - اگر دست‌کم یک دوره کامل بدون انجام ماموریت گذشته باشد، زنجیره صفر می‌شود.
        خروجی: True اگر چیزی تغییر کرد.
        """
        today = today or _dt.date.today()
        changed = False
        for m in self.missions:
            cur = models.mission_period_key(m.repeat, today)
            last = jalali.parse_deadline(m.last_done) if m.last_done else None
            if m.done and (last is None or models.mission_period_key(m.repeat, last) != cur):
                m.done = False
                changed = True
            if last is None:
                if m.streak != 0:
                    m.streak = 0
                    changed = True
                if m.done:
                    m.done = False
                    changed = True
                continue
            if models.mission_period_key(m.repeat, last) == cur:
                continue
            if models.mission_period_key(m.repeat, last) == \
                    models.previous_mission_period_key(m.repeat, today):
                continue
            if m.streak != 0:
                m.streak = 0
                changed = True
        return changed

    def toggle_mission(self, mission: models.Mission, day: _dt.date | None = None) -> bool:
        """تغییر وضعیت انجام ماموریت در دوره جاری همراه با به‌روزرسانی زنجیره.

        خروجی: وضعیت جدید done.
        """
        day = day or _dt.date.today()
        self.sync_missions(day)
        if mission.done:
            mission.done = False
            mission.streak = max(0, mission.streak - 1)
            return False
        cur = models.mission_period_key(mission.repeat, day)
        last = jalali.parse_deadline(mission.last_done) if mission.last_done else None
        if last is not None and models.mission_period_key(mission.repeat, last) in (
                cur, models.previous_mission_period_key(mission.repeat, day)):
            mission.streak += 1
        else:
            mission.streak = 1
        mission.done = True
        mission.last_done = day.isoformat()
        mission.best_streak = max(mission.best_streak, mission.streak)
        return True

    def reset_all(self):
        """پاک‌کردن کل داده‌ها (فقط تنظیمات پیش‌فرض می‌ماند)."""
        self.roadmaps = []
        self.university = models.University()
        self.goals = []
        self.missions = []
        self.achievements = []
        self.deadlines = []
        self.study_logs = []
        self.planned = []
        self.monthly_plans = {}
        self.daily_plans = {}
        self.settings = dict(DEFAULT_STORE["settings"])

    # ------------------------------------------------------------ ددلاین‌های دستی/فایل

    def all_deadlines(self) -> list[dict]:
        """همه ددلاین‌ها (دستی + فایل‌ها + ددلاین تسک‌های رودمپ) مرتب‌شده.

        خروجی: لیستی از dict با کلیدهای kind/obj برای نمایش یکپارچه.
        """
        today = _dt.date.today()
        out = []
        for d in self.deadlines:
            out.append({
                "kind": "manual" if d.kind == "manual" else "file",
                "title": d.title,
                "date": d.date,
                "source": d.source,
                "category": d.category,
                "notes": d.notes,
                "done": d.done,
                "obj": d,
            })
        for rm in self.roadmaps:
            for t in rm.all_tasks():
                if t.deadline:
                    out.append({
                        "kind": "task",
                        "title": t.activity,
                        "date": t.deadline,
                        "source": rm.name,
                        "category": t.phase,
                        "notes": t.notes,
                        "done": t.is_done,
                        "obj": t,
                    })
        out.sort(key=lambda x: (x["date"] - today).days if x["date"] else 0)
        return out

    def deadline_sources(self) -> list[str]:
        """منابع موجود برای سوییچ: «همه»، «دستی»، «تسک‌های رودمپ»، و هر فایل ایمپورت‌شده."""
        sources = ["همه", models.SOURCE_MANUAL, "تسک‌های رودمپ"]
        file_sources = sorted({d.source for d in self.deadlines if d.kind == "file"})
        return sources + file_sources
