"""مدل‌های داده پلنر — Task، Roadmap، Course، Semester، Goal، Mission، Achievement."""
from __future__ import annotations

import datetime as _dt
import uuid
from dataclasses import dataclass, field

from . import jalali

STATUS_DONE = "Done"
STATUS_IN_PROGRESS = "In Progress"
STATUS_NOT_DONE = "Not Done"

STATUS_LABELS = {
    STATUS_DONE: "انجام شد",
    STATUS_IN_PROGRESS: "در حال انجام",
    STATUS_NOT_DONE: "شروع نشده",
}

REPEAT_DAILY = "روزانه"
REPEAT_WEEKLY = "هفتگی"
REPEAT_MONTHLY = "ماهانه"

SOURCE_MANUAL = "دستی"   # منبع ددلاین‌های دستی


def _uid() -> str:
    return uuid.uuid4().hex[:12]


def _to_int(value, default: int = 0) -> int:
    """تبدیل ایمن به عدد صحیح (برای داده‌های قدیمی/نامعتبر)."""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


_STATUS_ALIASES = {
    "done": STATUS_DONE,
    "complete": STATUS_DONE,
    "completed": STATUS_DONE,
    "انجام شد": STATUS_DONE,
    "in progress": STATUS_IN_PROGRESS,
    "in_progress": STATUS_IN_PROGRESS,
    "inprogress": STATUS_IN_PROGRESS,
    "doing": STATUS_IN_PROGRESS,
    "در حال انجام": STATUS_IN_PROGRESS,
    "not done": STATUS_NOT_DONE,
    "not_done": STATUS_NOT_DONE,
    "todo": STATUS_NOT_DONE,
    "شروع نشده": STATUS_NOT_DONE,
}


def normalize_status(status) -> str:
    """نرمال‌سازی وضعیت تسک به یکی از سه مقدار استاندارد."""
    if status in STATUS_LABELS:
        return status
    key = str(status or "").strip().lower()
    return _STATUS_ALIASES.get(key, STATUS_NOT_DONE)


@dataclass
class Task:
    """یک فعالیت در فاز یک رودمپ.

    سازگار با هر دو فرمت ورودی:
    - ai_planner: phase/activity/status/progress_pct/created_at
    - migration: phase/category/activity/deadline/status/notes/created_at
    """

    phase: str = ""
    activity: str = ""
    status: str = STATUS_NOT_DONE
    progress_pct: int = 0
    category: str = ""
    deadline: _dt.date | None = None
    notes: str = ""
    created_at: str = ""
    id: str = field(default_factory=_uid)

    def __post_init__(self):
        if not self.created_at:
            self.created_at = _dt.datetime.now().isoformat()
        self.status = normalize_status(self.status)
        self.progress_pct = max(0, min(100, _to_int(self.progress_pct)))
        if self.status == STATUS_DONE:
            self.progress_pct = 100
        elif self.status == STATUS_NOT_DONE:
            self.progress_pct = 0

    @property
    def is_done(self) -> bool:
        return self.status == STATUS_DONE

    def effective_progress(self) -> int:
        if self.status == STATUS_DONE:
            return 100
        if self.status == STATUS_NOT_DONE:
            return 0
        return max(0, min(100, self.progress_pct))

    def to_dict(self, compat: str | None = None) -> dict:
        """تبدیل به dict. اگر compat مشخص شود، خروجی دقیقاً مطابق فرمت اصل است."""
        if compat == "ai_planner":
            return {
                "phase": self.phase,
                "activity": self.activity,
                "status": self.status,
                "progress_pct": self.progress_pct,
                "created_at": self.created_at,
            }
        if compat == "migration":
            return {
                "phase": self.phase,
                "category": self.category,
                "activity": self.activity,
                "deadline": self.deadline.isoformat() if self.deadline else "",
                "status": self.status,
                "notes": self.notes,
                "created_at": self.created_at,
            }
        return {
            "id": self.id,
            "phase": self.phase,
            "category": self.category,
            "activity": self.activity,
            "status": self.status,
            "progress_pct": self.progress_pct,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "notes": self.notes,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(
            id=data.get("id") or _uid(),
            phase=str(data.get("phase", "") or ""),
            category=str(data.get("category", "") or ""),
            activity=str(data.get("activity", "") or ""),
            status=normalize_status(data.get("status", STATUS_NOT_DONE)),
            progress_pct=_to_int(data.get("progress_pct")),
            deadline=jalali.parse_deadline(data.get("deadline")),
            notes=str(data.get("notes", "") or ""),
            created_at=data.get("created_at", "") or _dt.datetime.now().isoformat(),
        )


@dataclass
class Phase:
    """فاز یک رودمپ."""

    name: str
    tasks: list[Task] = field(default_factory=list)
    order: int = 0
    color: str = "#4f8cff"

    def progress(self) -> float:
        if not self.tasks:
            return 0.0
        return sum(t.effective_progress() for t in self.tasks) / len(self.tasks)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "order": self.order,
            "color": self.color,
            "tasks": [t.to_dict() for t in self.tasks],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Phase":
        return cls(
            name=data["name"],
            order=int(data.get("order") or 0),
            color=data.get("color", "#4f8cff"),
            tasks=[Task.from_dict(t) for t in data.get("tasks", [])],
        )


@dataclass
class Roadmap:
    """یک نقشه راه کامل (مثلاً «AI و دیتا» یا «مهاجرت آلمان»)."""

    name: str
    phases: list[Phase] = field(default_factory=list)
    kind: str = "generic"  # generic | education | migration
    color: str = "#4f8cff"
    icon: str = "🚀"
    id: str = field(default_factory=_uid)
    created_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = _dt.datetime.now().isoformat()

    def all_tasks(self) -> list[Task]:
        return [t for p in self.phases for t in p.tasks]

    def progress(self) -> float:
        return sum(p.progress() for p in self.phases) / len(self.phases) if self.phases else 0.0

    def stats(self) -> dict:
        tasks = self.all_tasks()
        done = sum(1 for t in tasks if t.is_done)
        inprog = sum(1 for t in tasks if t.status == STATUS_IN_PROGRESS)
        return {
            "total": len(tasks),
            "done": done,
            "in_progress": inprog,
            "not_done": len(tasks) - done - inprog,
            "progress": self.progress(),
        }

    def phase_by_name(self, name: str) -> Phase | None:
        return next((p for p in self.phases if p.name == name), None)

    def add_phase(self, name: str) -> Phase:
        phase = Phase(name=name, order=len(self.phases))
        self.phases.append(phase)
        return phase

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "color": self.color,
            "icon": self.icon,
            "created_at": self.created_at,
            "phases": [p.to_dict() for p in self.phases],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Roadmap":
        return cls(
            id=data.get("id") or _uid(),
            name=data["name"],
            kind=data.get("kind", "generic"),
            color=data.get("color", "#4f8cff"),
            icon=data.get("icon", "🚀"),
            created_at=data.get("created_at", ""),
            phases=[Phase.from_dict(p) for p in data.get("phases", [])],
        )


# ---------------------------------------------------------------- دانشگاه

@dataclass
class Course:
    """یک درس دانشگاهی — مطابق university_data.json."""

    name: str
    credits: int
    grade: float | None = None
    semester: str = ""
    is_planned: bool = False

    @property
    def has_grade(self) -> bool:
        """نمره ثبت‌شده دارد (صفر به معنی ثبت‌نشده است)."""
        return self.grade is not None and self.grade > 0

    @property
    def is_passed(self) -> bool:
        """درس با نمره قبولی (حداقل ۱۰) گذرانده شده است."""
        return self.has_grade and self.grade >= 10

    @property
    def is_failed(self) -> bool:
        """درس با نمره کمتر از ۱۰ مردود شده است."""
        return self.has_grade and self.grade < 10

    @property
    def status_label(self) -> str:
        if self.is_planned:
            return "برنامه‌ریزی‌شده"
        if not self.has_grade:
            return "جاری"
        return "گذرانده" if self.is_passed else "مردود"

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "credits": self.credits,
            "grade": self.grade,
            "semester": self.semester,
            "is_planned": self.is_planned,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Course":
        grade = data.get("grade")
        return cls(
            name=str(data["name"]),
            credits=max(0, _to_int(data.get("credits"))),
            grade=None if grade in (None, "") else float(grade),
            semester=str(data.get("semester", "") or ""),
            is_planned=bool(data.get("is_planned", False)),
        )


@dataclass
class Semester:
    """یک ترم تحصیلی."""

    name: str
    year: int = 0
    courses: list[Course] = field(default_factory=list)

    def gpa(self) -> float:
        """معدل وزنی ترم روی همه دروس نمره‌دار (شامل درس‌های افتاده)."""
        graded = [c for c in self.courses if c.has_grade]
        total_credits = sum(c.credits for c in graded)
        if not total_credits:
            return 0.0
        return sum((c.grade or 0) * c.credits for c in graded) / total_credits

    def total_credits(self) -> int:
        return sum(c.credits for c in self.courses)

    def passed_credits(self) -> int:
        return sum(c.credits for c in self.courses if c.is_passed)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "year": self.year,
            "courses": [c.to_dict() for c in self.courses],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Semester":
        return cls(
            name=data["name"],
            year=int(data.get("year") or 0),
            courses=[Course.from_dict(c) for c in data.get("courses", [])],
        )


@dataclass
class University:
    """کل اطلاعات دانشگاه."""

    semesters: list[Semester] = field(default_factory=list)

    def overall_gpa(self) -> float:
        total_credits = 0
        total_points = 0.0
        for s in self.semesters:
            for c in s.courses:
                if c.has_grade:
                    total_credits += c.credits
                    total_points += (c.grade or 0) * c.credits
        return total_points / total_credits if total_credits else 0.0

    def total_passed_credits(self) -> int:
        return sum(s.passed_credits() for s in self.semesters)

    def to_dict(self) -> dict:
        return {"semesters": [s.to_dict() for s in self.semesters]}

    @classmethod
    def from_dict(cls, data: dict) -> "University":
        return cls(semesters=[Semester.from_dict(s) for s in data.get("semesters", [])])


# ---------------------------------------------------------------- اهداف

@dataclass
class Goal:
    """هدف بلندمدت با پیشرفت."""

    title: str
    target_date: _dt.date | None = None
    progress_pct: int = 0
    roadmap_id: str = ""
    notes: str = ""
    category: str = ""
    done: bool = False
    id: str = field(default_factory=_uid)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "progress_pct": self.progress_pct,
            "roadmap_id": self.roadmap_id,
            "category": self.category,
            "notes": self.notes,
            "done": self.done,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Goal":
        return cls(
            id=data.get("id") or _uid(),
            title=str(data["title"]),
            target_date=jalali.parse_deadline(data.get("target_date")),
            progress_pct=max(0, min(100, _to_int(data.get("progress_pct")))),
            roadmap_id=data.get("roadmap_id", "") or "",
            category=data.get("category", "") or "",
            notes=data.get("notes", "") or "",
            done=bool(data.get("done", False)),
        )


@dataclass
class Mission:
    """ماموریت تکرارشونده (روزانه/هفتگی/ماهانه) با زنجیره."""

    title: str
    repeat: str = REPEAT_DAILY
    streak: int = 0
    best_streak: int = 0
    last_done: str = ""  # تاریخ ISO آخرین انجام
    done: bool = False   # آیا در دوره جاری انجام شده
    id: str = field(default_factory=_uid)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "repeat": self.repeat,
            "streak": self.streak,
            "best_streak": self.best_streak,
            "last_done": self.last_done,
            "done": self.done,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Mission":
        return cls(
            id=data.get("id") or _uid(),
            title=str(data["title"]),
            repeat=data.get("repeat", REPEAT_DAILY) or REPEAT_DAILY,
            streak=max(0, _to_int(data.get("streak"))),
            best_streak=max(0, _to_int(data.get("best_streak"))),
            last_done=data.get("last_done", "") or "",
            done=bool(data.get("done", False)),
        )


def _jalali_month_key(day: _dt.date) -> tuple[int, int]:
    jy, jm, _ = jalali.date_to_jalali(day)
    return jy, jm


def mission_period_key(repeat: str, day: _dt.date):
    """کلید دوره جاری یک ماموریت برای تاریخ داده‌شده.

    روزانه = خود روز، هفتگی = هفته شنبه‌محور، ماهانه = ماه شمسی.
    """
    if repeat == REPEAT_WEEKLY:
        week_start = day - _dt.timedelta(days=(day.weekday() + 2) % 7)
        return week_start.year, week_start.month, week_start.day
    if repeat == REPEAT_MONTHLY:
        return _jalali_month_key(day)
    return day.year, day.month, day.day


def previous_mission_period_key(repeat: str, day: _dt.date):
    """کلید دورهٔ قبل از دورهٔ جاریِ تاریخ داده‌شده."""
    if repeat == REPEAT_WEEKLY:
        week_start = day - _dt.timedelta(days=(day.weekday() + 2) % 7) - _dt.timedelta(days=7)
        return week_start.year, week_start.month, week_start.day
    if repeat == REPEAT_MONTHLY:
        jy, jm = _jalali_month_key(day)
        return (jy - 1, 12) if jm == 1 else (jy, jm - 1)
    prev = day - _dt.timedelta(days=1)
    return prev.year, prev.month, prev.day


@dataclass
class Deadline:
    """ددلاین مستقل — دستی یا ایمپورت‌شده از فایل جیسون (تسک‌های رودمپ جدا هستند)."""

    title: str
    date: _dt.date
    source: str = SOURCE_MANUAL  # «دستی» یا نام فایل ایمپورت‌شده
    kind: str = "manual"         # manual | file
    category: str = ""
    notes: str = ""
    done: bool = False
    id: str = field(default_factory=_uid)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "date": self.date.isoformat(),
            "source": self.source,
            "kind": self.kind,
            "category": self.category,
            "notes": self.notes,
            "done": self.done,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Deadline":
        return cls(
            id=data.get("id") or _uid(),
            title=data.get("title", "") or "",
            date=jalali.parse_deadline(data.get("date")) or _dt.date.today(),
            source=data.get("source", "") or SOURCE_MANUAL,
            kind=data.get("kind", "") or "manual",
            category=data.get("category", "") or "",
            notes=data.get("notes", "") or "",
            done=bool(data.get("done", False)),
        )


@dataclass
class Achievement:
    """دستاورد ثبت‌شده."""

    title: str
    date: _dt.date | None = None
    category: str = ""
    notes: str = ""
    id: str = field(default_factory=_uid)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "date": self.date.isoformat() if self.date else None,
            "category": self.category,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Achievement":
        return cls(
            id=data.get("id") or _uid(),
            title=data["title"],
            date=jalali.parse_deadline(data.get("date")),
            category=data.get("category", "") or "",
            notes=data.get("notes", "") or "",
        )


@dataclass
class PlannedActivity:
    """یک فعالیت برنامه‌ریزی‌شده برای تاریخ مشخص (پلنر روزانه/ماهانه)."""

    date: _dt.date
    title: str
    time: str = ""          # "HH:MM" یا خالی
    duration_min: int = 0
    category: str = ""
    roadmap_id: str = ""
    task_activity: str = ""  # اتصال به تسک رودمپ
    notes: str = ""
    done: bool = False
    id: str = field(default_factory=_uid)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "date": self.date.isoformat(),
            "title": self.title,
            "time": self.time,
            "duration_min": self.duration_min,
            "category": self.category,
            "roadmap_id": self.roadmap_id,
            "task_activity": self.task_activity,
            "notes": self.notes,
            "done": self.done,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PlannedActivity":
        return cls(
            id=data.get("id") or _uid(),
            date=jalali.parse_deadline(data.get("date")) or _dt.date.today(),
            title=str(data.get("title", "") or ""),
            time=jalali.normalize_time(data.get("time", "")) or "",
            duration_min=max(0, _to_int(data.get("duration_min"))),
            category=data.get("category", "") or "",
            roadmap_id=data.get("roadmap_id", "") or "",
            task_activity=data.get("task_activity", "") or "",
            notes=data.get("notes", "") or "",
            done=bool(data.get("done", False)),
        )


# ثابت‌های پلنر ماهانه (ساختار برگه: حداقل ۱۰ ردیف اولویت × ۳۱ روز + ۱۰ عادت)
MONTHLY_ROWS = 10
MONTHLY_MAX_ROWS = 60   # سقف ردیف‌های اولویت (۱۰ پایه + موارد اضافه)
MONTHLY_DAYS = 31
MONTHLY_HABITS = 10

# ثابت‌های پلنر روزانه (طرح Daily Planner: اهداف، اولویت، حال‌وهوا، آب، مرور)
DAILY_GOALS = 3
DAILY_MOOD_MAX = 5          # ۵ حالت چهره (اندیس ۰..۴؛ -۱ یعنی انتخاب‌نشده)
DAILY_WATER_MAX = 5         # ۵ لیوان
DAILY_REVIEW_ITEMS = 3      # سه پرسش مرور پایان روز
DAILY_TODO_ROWS = 12        # ردیف‌های چک‌لیست «کارهای امروز»
DAILY_SCHEDULE_START = 6    # ۰۶:۰۰
DAILY_SCHEDULE_END = 23     # تا ۲۲:۰۰ (خارج از بازه)
DAILY_SCHEDULE_SLOTS = DAILY_SCHEDULE_END - DAILY_SCHEDULE_START


@dataclass
class MonthlyHabit:
    """یک عادت در کادر «عادت و پیگیری» پلنر ماهانه."""

    label: str = ""
    done: bool = False

    def to_dict(self) -> dict:
        return {"label": self.label, "done": bool(self.done)}

    @classmethod
    def from_dict(cls, data) -> "MonthlyHabit":
        if not isinstance(data, dict):
            return cls()
        return cls(label=str(data.get("label", "") or ""), done=bool(data.get("done", False)))


@dataclass
class MonthlyPlan:
    """پلنر ماهانه یک ماه شمسی: ۱۰ اولویت پایه (قابل افزودن)، جدول علامت روزها، ۱۰ عادت و یادداشت."""

    jy: int
    jm: int
    priorities: list[str] = field(default_factory=lambda: [""] * MONTHLY_ROWS)
    marks: set[str] = field(default_factory=set)  # کلیدهای "row:day" با row=0..rows-1 و day=1..31
    habits: list[MonthlyHabit] = field(default_factory=lambda: [MonthlyHabit() for _ in range(MONTHLY_HABITS)])
    notes: str = ""

    def __post_init__(self):
        self.jy = _to_int(self.jy)
        self.jm = max(1, min(12, _to_int(self.jm, 1)))
        priorities = [str(p or "") for p in (self.priorities or [])][:MONTHLY_MAX_ROWS]
        self.priorities = priorities + [""] * max(0, MONTHLY_ROWS - len(priorities))
        rows = len(self.priorities)
        clean_marks: set[str] = set()
        for raw in self.marks or []:
            try:
                row_s, day_s = str(raw).split(":")
                row, day = int(row_s), int(day_s)
            except (ValueError, TypeError):
                continue
            if 0 <= row < rows and 1 <= day <= MONTHLY_DAYS:
                clean_marks.add(f"{row}:{day}")
        self.marks = clean_marks
        habits = [h if isinstance(h, MonthlyHabit) else MonthlyHabit.from_dict(h)
                  for h in (self.habits or [])][:MONTHLY_HABITS]
        self.habits = habits + [MonthlyHabit() for _ in range(MONTHLY_HABITS - len(habits))]
        self.notes = str(self.notes or "")

    @staticmethod
    def key_for(jy: int, jm: int) -> str:
        return f"{int(jy):04d}-{int(jm):02d}"

    def key(self) -> str:
        return self.key_for(self.jy, self.jm)

    @property
    def rows(self) -> int:
        """تعداد فعلی ردیف‌های اولویت (دست‌کم MONTHLY_ROWS)."""
        return len(self.priorities)

    def add_priority(self, text: str = "") -> int | None:
        """افزودن یک ردیف اولویت جدید؛ شماره ردیف یا None اگر به سقف رسیده باشد."""
        if len(self.priorities) >= MONTHLY_MAX_ROWS:
            return None
        self.priorities.append(str(text or ""))
        return len(self.priorities) - 1

    def can_remove_priority(self, row: int) -> bool:
        """فقط ردیف‌های اضافه (بعد از ۱۰ ردیف پایه) قابل حذف‌اند."""
        return MONTHLY_ROWS <= row < len(self.priorities)

    def remove_priority(self, row: int) -> bool:
        """حذف ردیف اضافه و جابه‌جایی علامت‌های ردیف‌های بعد از آن."""
        if not self.can_remove_priority(row):
            return False
        del self.priorities[row]
        new_marks: set[str] = set()
        for raw in self.marks:
            r_s, d_s = raw.split(":")
            r = int(r_s)
            if r == row:
                continue
            if r > row:
                r -= 1
            new_marks.add(f"{r}:{d_s}")
        self.marks = new_marks
        return True

    def is_marked(self, row: int, day: int) -> bool:
        return f"{int(row)}:{int(day)}" in self.marks

    def toggle_mark(self, row: int, day: int) -> bool:
        """تغییر علامت خانه (ردیف/روز)؛ وضعیت جدید را برمی‌گرداند."""
        if not (0 <= row < len(self.priorities) and 1 <= day <= MONTHLY_DAYS):
            return False
        key = f"{row}:{day}"
        if key in self.marks:
            self.marks.discard(key)
            return False
        self.marks.add(key)
        return True

    def to_dict(self) -> dict:
        return {
            "jy": self.jy,
            "jm": self.jm,
            "priorities": list(self.priorities),
            "marks": sorted(self.marks, key=lambda s: tuple(int(x) for x in s.split(":"))),
            "habits": [h.to_dict() for h in self.habits],
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data) -> "MonthlyPlan":
        data = data if isinstance(data, dict) else {}
        priorities = data.get("priorities")
        marks = data.get("marks")
        habits = data.get("habits")
        return cls(
            jy=_to_int(data.get("jy")),
            jm=_to_int(data.get("jm"), 1),
            priorities=list(priorities) if isinstance(priorities, (list, tuple)) else [],
            marks=set(marks) if isinstance(marks, (list, tuple, set)) else set(),
            habits=([MonthlyHabit.from_dict(h) for h in habits]
                    if isinstance(habits, (list, tuple)) else []),
            notes=str(data.get("notes") or ""),
        )


@dataclass
class DailyTodo:
    """یک ردیف «کارهای امروز» در پلنر روزانه."""

    text: str = ""
    done: bool = False

    def to_dict(self) -> dict:
        return {"text": self.text, "done": bool(self.done)}

    @classmethod
    def from_dict(cls, data) -> "DailyTodo":
        if isinstance(data, dict):
            return cls(text=str(data.get("text") or ""), done=bool(data.get("done", False)))
        if isinstance(data, str):
            return cls(text=data)
        return cls()


@dataclass
class DailyPlan:
    """پلنر روزانه یک تاریخ: اهداف، اولویت، حال‌وهوا، آب، کارها، زمان‌بندی، یادداشت و مرور."""

    date: _dt.date
    goals: list[str] = field(default_factory=lambda: [""] * DAILY_GOALS)
    priorities: list[bool] = field(default_factory=lambda: [False] * 3)  # زیاد/متوسط/کم
    mood: int = -1                        # -1 یا 0..DAILY_MOOD_MAX-1
    water: int = 0                        # 0..DAILY_WATER_MAX
    todos: list[DailyTodo] = field(
        default_factory=lambda: [DailyTodo() for _ in range(DAILY_TODO_ROWS)])
    schedule: list[str] = field(
        default_factory=lambda: [""] * DAILY_SCHEDULE_SLOTS)  # ۰۶:۰۰ تا ۲۲:۰۰
    notes: str = ""
    review: list[bool] = field(default_factory=lambda: [False] * DAILY_REVIEW_ITEMS)

    def __post_init__(self):
        goals = [str(g or "") for g in (self.goals or [])][:DAILY_GOALS]
        self.goals = goals + [""] * max(0, DAILY_GOALS - len(goals))
        prios = list(self.priorities or [])[:3]
        self.priorities = [bool(p) for p in prios] + [False] * max(0, 3 - len(prios))
        try:
            mood = int(self.mood)
        except (TypeError, ValueError):
            mood = -1
        self.mood = mood if 0 <= mood < DAILY_MOOD_MAX else -1
        self.water = max(0, min(DAILY_WATER_MAX, _to_int(self.water)))
        todos = [t if isinstance(t, DailyTodo) else DailyTodo.from_dict(t)
                 for t in (self.todos or [])][:DAILY_TODO_ROWS]
        self.todos = todos + [DailyTodo() for _ in range(DAILY_TODO_ROWS - len(todos))]
        slots = [str(s or "") for s in (self.schedule or [])][:DAILY_SCHEDULE_SLOTS]
        self.schedule = slots + [""] * max(0, DAILY_SCHEDULE_SLOTS - len(slots))
        self.notes = str(self.notes or "")
        review = list(self.review or [])[:DAILY_REVIEW_ITEMS]
        self.review = [bool(r) for r in review] + [False] * max(0, DAILY_REVIEW_ITEMS - len(review))

    @staticmethod
    def key_for(day: _dt.date) -> str:
        return day.isoformat()

    def key(self) -> str:
        return self.key_for(self.date)

    def to_dict(self) -> dict:
        return {
            "date": self.date.isoformat(),
            "goals": list(self.goals),
            "priorities": list(self.priorities),
            "mood": self.mood,
            "water": self.water,
            "todos": [t.to_dict() for t in self.todos],
            "schedule": list(self.schedule),
            "notes": self.notes,
            "review": list(self.review),
        }

    @classmethod
    def from_dict(cls, data) -> "DailyPlan":
        data = data if isinstance(data, dict) else {}
        day = jalali.parse_deadline(data.get("date")) or _dt.date.today()
        goals = data.get("goals")
        prios = data.get("priorities")
        todos = data.get("todos")
        schedule = data.get("schedule")
        review = data.get("review")
        return cls(
            date=day,
            goals=list(goals) if isinstance(goals, (list, tuple)) else [],
            priorities=list(prios) if isinstance(prios, (list, tuple)) else [],
            mood=data.get("mood", -1),
            water=data.get("water", 0),
            todos=([DailyTodo.from_dict(t) for t in todos]
                   if isinstance(todos, (list, tuple)) else []),
            schedule=(list(schedule) if isinstance(schedule, (list, tuple)) else []),
            notes=str(data.get("notes") or ""),
            review=list(review) if isinstance(review, (list, tuple)) else [],
        )


@dataclass
class StudyLog:
    """ثبت یک جلسه مطالعه (پومودورو یا دستی) — چی خوانده شد و چقدر."""

    date: _dt.date
    minutes: int
    topic: str = ""          # چی خوانده شد
    category: str = ""
    roadmap_id: str = ""
    task_activity: str = ""
    source: str = "manual"   # manual | pomodoro
    notes: str = ""
    id: str = field(default_factory=_uid)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "date": self.date.isoformat(),
            "minutes": self.minutes,
            "topic": self.topic,
            "category": self.category,
            "roadmap_id": self.roadmap_id,
            "task_activity": self.task_activity,
            "source": self.source,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StudyLog":
        return cls(
            id=data.get("id") or _uid(),
            date=jalali.parse_deadline(data.get("date")) or _dt.date.today(),
            minutes=max(0, _to_int(data.get("minutes"))),
            topic=data.get("topic", "") or "",
            category=data.get("category", "") or "",
            roadmap_id=data.get("roadmap_id", "") or "",
            task_activity=data.get("task_activity", "") or "",
            source=data.get("source", "") or "manual",
            notes=data.get("notes", "") or "",
        )
