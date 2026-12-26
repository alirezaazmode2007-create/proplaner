"""تقویم جلالی (شمسی) — تبدیل مستقل بدون وابستگی خارجی.

الگوریتم تبدیل بر اساس تقویم رسمی ایران (جلالی) با سال کبیسه ۳۳ ساله.
"""
from __future__ import annotations

import datetime as _dt
import re as _re

PERSIAN_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]

WEEKDAYS_FA = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]

_DIGIT_MAP = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def to_persian_digits(text: str) -> str:
    """تبدیل ارقام لاتین به فارسی."""
    return str(text).translate(_DIGIT_MAP)


def _div(a: int, b: int) -> int:
    return a // b


def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    """تبدیل تاریخ میلادی به جلالی (برگشت: سال، ماه، روز)."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy - 1600
    gm2 = gm - 1
    gd2 = gd - 1

    g_day_no = 365 * gy2 + _div(gy2 + 3, 4) - _div(gy2 + 99, 100) + _div(gy2 + 399, 400)
    g_day_no += g_d_m[gm2]
    if gm2 > 1 and ((gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)):
        g_day_no += 1
    g_day_no += gd2

    j_day_no = g_day_no - 79
    j_np = _div(j_day_no, 12053)
    j_day_no %= 12053
    jy = 979 + 33 * j_np + 4 * _div(j_day_no, 1461)
    j_day_no %= 1461
    if j_day_no >= 366:
        jy += _div(j_day_no - 1, 365)
        j_day_no = (j_day_no - 1) % 365

    months_days = [31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, 29]
    # ۱۱ ماه اول جدا می‌شوند؛ باقی‌مانده (۱ تا ۳۰) روز اسفند است
    # (در سال کبیسه روز ۳۰ اسفند هم وجود دارد).
    for i, days in enumerate(months_days[:11]):
        if j_day_no < days:
            return jy, i + 1, j_day_no + 1
        j_day_no -= days
    return jy, 12, j_day_no + 1


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> tuple[int, int, int]:
    """تبدیل تاریخ جلالی به میلادی (برگشت: سال، ماه، روز)."""
    jy2 = jy - 979
    jm2 = jm - 1
    jd2 = jd - 1

    j_day_no = 365 * jy2 + _div(jy2, 33) * 8 + _div(jy2 % 33 + 3, 4)
    months_days = [31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, 29]
    for i in range(jm2):
        j_day_no += months_days[i]
    j_day_no += jd2

    g_day_no = j_day_no + 79
    gy = 1600 + 400 * _div(g_day_no, 146097)
    g_day_no %= 146097
    leap = True
    if g_day_no >= 36525:
        g_day_no -= 1
        gy += 100 * _div(g_day_no, 36524)
        g_day_no %= 36524
        if g_day_no >= 365:
            g_day_no += 1
        else:
            leap = False
    gy += 4 * _div(g_day_no, 1461)
    g_day_no %= 1461
    if g_day_no >= 366:
        leap = False
        g_day_no -= 1
        gy += _div(g_day_no, 365)
        g_day_no %= 365

    g_d_m = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if leap:
        g_d_m[2] = 29
    gm = 0
    gd = g_day_no
    for i in range(1, 13):
        if gd < g_d_m[i]:
            gm = i
            break
        gd -= g_d_m[i]
    return gy, gm, gd + 1


def _jalali_year_start_day_no(jy: int) -> int:
    """شماره روز شروع سال جلالی نسبت به مبدأ الگوریتم (979)."""
    jy2 = jy - 979
    return 365 * jy2 + _div(jy2, 33) * 8 + _div(jy2 % 33 + 3, 4)


def is_jalali_leap(jy: int) -> bool:
    """تشخیص سال کبیسه شمسی (سال ۳۶۶ روزه)."""
    return _jalali_year_start_day_no(jy + 1) - _jalali_year_start_day_no(jy) == 366


def jalali_month_days(jy: int, jm: int) -> int:
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if is_jalali_leap(jy) else 29


def date_to_jalali(date: _dt.date) -> tuple[int, int, int]:
    return gregorian_to_jalali(date.year, date.month, date.day)


def jalali_to_date(jy: int, jm: int, jd: int) -> _dt.date:
    gy, gm, gd = jalali_to_gregorian(jy, jm, jd)
    return _dt.date(gy, gm, gd)


def format_jalali(date: _dt.date | None, with_weekday: bool = False,
                  persian_digits: bool = True) -> str:
    """قالب‌بندی تاریخ به شمسی: «۱۴۰۴/۰۷/۰۸» یا «سه‌شنبه ۸ مهر ۱۴۰۴»."""
    if date is None:
        return "—"
    jy, jm, jd = date_to_jalali(date)
    if with_weekday:
        # WEEKDAYS_FA از دوشنبه شروع می‌شود و weekday() پایتون هم دوشنبه=۰ است
        weekday = WEEKDAYS_FA[date.weekday()]
        text = f"{weekday} {jd} {PERSIAN_MONTHS[jm - 1]} {jy}"
    else:
        text = f"{jy:04d}/{jm:02d}/{jd:02d}"
    return to_persian_digits(text) if persian_digits else text


def days_between(a: _dt.date, b: _dt.date) -> int:
    """تعداد روز از a تا b (مثبت یعنی b در آینده است)."""
    return (b - a).days


_RELATIVE_RE = _re.compile(r"(\d+)([dwm])")
_JALALI_RE = _re.compile(r"^(\d{4})[/\-.](\d{1,2})[/\-.](\d{1,2})$")


def _from_persian_digits(text: str) -> str:
    """تبدیل ارقام فارسی/عربی به لاتین."""
    table = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    return str(text).translate(table)


_TIME_RE = _re.compile(r"^(\d{1,2})[:：.](\d{1,2})$")


def normalize_time(value) -> str | None:
    """نرمال‌سازی ساعت ورودی به «HH:MM».

    ورودی خالی → ""، ورودی معتبر مثل «9:5» یا «۰۹:۳۰» → «09:05»/«09:30،
    ورودی نامعتبر → None.
    """
    if value is None:
        return ""
    text = _from_persian_digits(str(value).strip())
    if not text:
        return ""
    m = _TIME_RE.match(text)
    if not m:
        return None
    hour, minute = int(m.group(1)), int(m.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return f"{hour:02d}:{minute:02d}"


def parse_deadline(value) -> _dt.date | None:
    """تبدیل مقدار ددلاین به date میلادی.

    فرمت‌های پذیرفته: ISO میلادی (YYYY-MM-DD)، شمسی (YYYY/MM/DD با ارقام فارسی یا لاتین)،
    یا object از نوع date/datetime.
    """
    if value is None:
        return None
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    text = _from_persian_digits(str(value).strip())
    if not text or text in ("-", "None", "null"):
        return None
    m = _JALALI_RE.match(text)
    if m:
        jy, jm, jd = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1300 <= jy <= 1500:
            if 1 <= jm <= 12 and 1 <= jd <= 30 and jd <= jalali_month_days(jy, jm):
                try:
                    return jalali_to_date(jy, jm, jd)
                except ValueError:
                    return None
            return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return _dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def deadline_label(date: _dt.date | None, today: _dt.date | None = None) -> tuple[str, str]:
    """برچسب وضعیت ددلاین: (متن، کلید رنگ).

    کلیدها: overdue / today / soon / normal
    """
    if date is None:
        return "بدون ددلاین", "normal"
    today = today or _dt.date.today()
    diff = (date - today).days
    if diff < 0:
        return f"{to_persian_digits(-diff)} روز گذشته", "overdue"
    if diff == 0:
        return "امروز", "today"
    if diff <= 7:
        return f"{to_persian_digits(diff)} روز مانده", "soon"
    return f"{to_persian_digits(diff)} روز مانده", "normal"
