"""گزارش‌گیری — خروجی HTML حرفه‌ای RTL و CSV."""
from __future__ import annotations

import csv
import datetime as _dt
import html
import math

from ..core import jalali, models

ACCENT = "#7c5cff"
GREEN = "#2ecc71"
ORANGE = "#f59e0b"
RED = "#ef4444"


def _fa(value) -> str:
    """تبدیل ارقام به فارسی برای نمایش در گزارش."""
    return jalali.to_persian_digits(str(value))


def _fa_num(value: float, digits: int = 2) -> str:
    """عدد اعشاری با ارقام و ممیز فارسی."""
    return _fa(f"{value:.{digits}f}").replace(".", "٫")


def _ring_svg(pct: float, color: str = ACCENT, size: int = 120) -> str:
    """حلقه پیشرفت SVG مستقل برای گزارش HTML."""
    r = size / 2 - 10
    circ = 2 * math.pi * r
    pct = max(0.0, min(100.0, float(pct)))
    filled = circ * pct / 100
    return f"""
    <svg width="{size}" height="{size}" viewBox="0 0 {size} {size}">
      <circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="#2e3450" stroke-width="10"/>
      <circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="{color}" stroke-width="10"
        stroke-linecap="round" stroke-dasharray="{filled:.1f} {circ:.1f}"
        transform="rotate(-90 {size/2} {size/2})"/>
      <text x="50%" y="52%" text-anchor="middle" dominant-baseline="middle"
        fill="#e8eaf2" font-size="24" font-weight="bold">{_fa(int(round(pct)))}٪</text>
    </svg>"""


def _bar_svg(label: str, pct: float, color: str = ACCENT, width: int = 420) -> str:
    pct = max(0.0, min(100.0, float(pct)))
    w = int(width * pct / 100)
    return f"""
    <div style="margin:6px 0">
      <div style="display:flex;justify-content:space-between;font-size:12px;color:#8b91a8">
        <span>{html.escape(label)}</span><span>{_fa(int(round(pct)))}٪</span></div>
      <div style="background:#222740;border-radius:7px;height:14px">
        <div style="background:{color};border-radius:7px;height:14px;width:{w}px;max-width:{width}px"></div>
      </div>
    </div>"""


def export_html_report(store, path: str) -> str:
    """ساخت گزارش کامل HTML با راست‌به‌چپ و استایل تیره."""
    today = _dt.date.today()
    total_done = total_all = 0
    rm_sections = []
    active = store.active_roadmap()
    stats = {"total": 0, "done": 0, "in_progress": 0, "not_done": 0, "progress": 0.0}
    roadmaps_to_show = [active] if active else []

    for rm in roadmaps_to_show:
        stats = rm.stats()
        total_done += stats["done"]
        total_all += stats["total"]
        phase_rows = "".join(
            _bar_svg(p.name, p.progress(), rm.color) for p in rm.phases) or \
            "<p style='color:#8b91a8'>فازی ثبت نشده</p>"
        task_rows = ""
        for p in rm.phases:
            for t in p.tasks:
                color = {"Done": GREEN, "In Progress": ORANGE}.get(t.status, "#8b91a8")
                dl = (f"{jalali.format_jalali(t.deadline)}" if t.deadline else "—")
                status_fa = models.STATUS_LABELS.get(t.status, t.status)
                task_rows += (
                    f"<tr><td>{html.escape(p.name)}</td><td>{html.escape(t.activity)}</td>"
                    f"<td style='color:{color}'>{html.escape(status_fa)}</td>"
                    f"<td>{_fa(t.effective_progress())}٪</td><td>{dl}</td></tr>")
        rm_sections.append(f"""
        <div class="card">
          <h2>{rm.icon} {html.escape(rm.name)}</h2>
          <div style="display:flex;gap:30px;align-items:center;flex-wrap:wrap">
            {_ring_svg(stats['progress'], rm.color)}
            <div style="flex:1;min-width:300px">{phase_rows}</div>
          </div>
          <h3>تسک‌ها ({_fa(stats['done'])} از {_fa(stats['total'])} انجام‌شده)</h3>
          <table><tr><th>فاز</th><th>فعالیت</th><th>وضعیت</th><th>پیشرفت</th><th>ددلاین</th></tr>
          {task_rows or '<tr><td colspan="5">تسکی ثبت نشده</td></tr>'}</table>
        </div>""")

    # دانشگاه
    uni = store.university
    uni_rows = ""
    for s in uni.semesters:
        for c in s.courses:
            grade = "—" if not c.has_grade else _fa_num(c.grade or 0)
            status = c.status_label
            color = GREEN if c.is_passed else (RED if c.is_failed else "#8b91a8")
            uni_rows += (f"<tr><td>{html.escape(s.name)}</td><td>{html.escape(c.name)}</td>"
                         f"<td>{_fa(c.credits)}</td><td>{grade}</td>"
                         f"<td style='color:{color}'>{status}</td></tr>")
    if not uni_rows:
        uni_rows = '<tr><td colspan="5">درسی ثبت نشده</td></tr>'

    # اهداف و دستاوردها
    goals_html = "".join(
        f"<li><b>{html.escape(g.title)}</b> — {_fa(g.progress_pct)}٪"
        f"{' ✅' if g.done else ''} "
        f"{jalali.format_jalali(g.target_date) if g.target_date else ''}</li>"
        for g in store.goals)
    ach_html = "".join(
        f"<li>🏅 {html.escape(a.title)} — "
        f"{jalali.format_jalali(a.date, with_weekday=True) if a.date else '—'}</li>"
        for a in store.achievements)

    # ددلاین‌های پیش‌رو (امروز تا ۳۰ روز آینده) + عقب‌افتاده‌ها
    upcoming_all = store.upcoming_deadlines(30)
    upcoming = [x for x in upcoming_all if 0 <= x[2] <= 30]
    overdue = [x for x in upcoming_all if x[2] < 0]
    dl_items = []
    for t, rm_name, days in overdue[:10]:
        dl_items.append(
            f"<li>{html.escape(t.activity)} <span style='color:{RED}'>"
            f"عقب‌افتاده ({_fa(abs(days))} روز) — {html.escape(rm_name)}</span></li>")
    for t, rm_name, days in upcoming[:10]:
        when = "امروز" if days == 0 else f"{_fa(days)} روز دیگر"
        dl_items.append(
            f"<li>{html.escape(t.activity)} <span style='color:{ORANGE}'>"
            f"{when} — {html.escape(rm_name)}</span></li>")
    dl_html = "".join(dl_items)

    gpa = uni.overall_gpa()
    heading = "ددلاین‌های ۳۰ روز آینده" + (f" و {_fa(len(overdue))} عقب‌افتاده" if overdue else "")
    doc = f"""<!DOCTYPE html>
<html dir="rtl" lang="fa"><head><meta charset="utf-8">
<title>گزارش پلنر — {jalali.format_jalali(today)}</title>
<style>
  body {{ background:#12141d; color:#e8eaf2; font-family:'Vazirmatn','IRANSans',Tahoma,sans-serif;
         margin:0; padding:30px; }}
  h1 {{ font-size:26px }} h2 {{ color:{ACCENT} }} h3 {{ color:#8b91a8 }}
  .card {{ background:#1a1e2e; border:1px solid #2e3450; border-radius:16px;
          padding:22px; margin-bottom:20px }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; margin-top:10px }}
  th {{ background:#222740; padding:9px; text-align:right; border-radius:4px }}
  td {{ padding:8px; border-bottom:1px solid #2e3450 }}
  .kpi {{ display:flex; gap:16px; flex-wrap:wrap }}
  .kpi .card {{ flex:1; min-width:170px; text-align:center }}
  .kpiv {{ font-size:30px; font-weight:800; color:{ACCENT} }}
  ul {{ line-height:2 }}
</style></head><body>
<h1>📋 گزارش پلنر حرفه‌ای</h1>
<p style="color:#8b91a8">{jalali.format_jalali(today, with_weekday=True)}</p>

<div class="kpi">
  <div class="card"><div class="kpiv">{_fa(int(round(stats['progress'])))}٪</div>پیشرفت رودمپ فعال</div>
  <div class="card"><div class="kpiv">{_fa(total_done)} / {_fa(total_all)}</div>تسک انجام‌شده (رودمپ فعال)</div>
  <div class="card"><div class="kpiv">{_fa_num(gpa) if gpa else '—'}</div>معدل کل</div>
  <div class="card"><div class="kpiv">{_fa(uni.total_passed_credits())}</div>واحد گذرانده</div>
</div>

{rm_sections[0] if rm_sections else '<div class="card">رودمپی ثبت نشده است</div>'}

<div class="card"><h2>⏰ {heading}</h2><ul>{dl_html or '<li>ددلاینی در پیش نیست ✅</li>'}</ul></div>
<div class="card"><h2>🎓 وضعیت دانشگاه (معدل {_fa_num(gpa) if gpa else '—'})</h2>
<table><tr><th>ترم</th><th>درس</th><th>واحد</th><th>نمره</th><th>وضعیت</th></tr>{uni_rows}</table></div>
<div class="card"><h2>🎯 هدف‌ها</h2><ul>{goals_html or '<li>ثبت نشده</li>'}</ul></div>
<div class="card"><h2>🏅 دستاوردها</h2><ul>{ach_html or '<li>ثبت نشده</li>'}</ul></div>

<p style="color:#8b91a8;font-size:11px">تولیدشده توسط پلنر حرفه‌ای — {jalali.format_jalali(today)}</p>
</body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    return path


def export_tasks_csv(store, path: str) -> str:
    """خروجی CSV همه تسک‌های همه رودمپ‌ها (سازگار با Excel فارسی)."""
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["رودمپ", "فاز", "دسته", "فعالیت", "وضعیت", "پیشرفت",
                         "ددلاین", "یادداشت"])
        for rm in store.roadmaps:
            for p in rm.phases:
                for t in p.tasks:
                    writer.writerow([
                        rm.name, p.name, t.category, t.activity,
                        models.STATUS_LABELS.get(t.status, t.status),
                        t.effective_progress(),
                        jalali.format_jalali(t.deadline) if t.deadline else "",
                        t.notes])
    return path


def export_university_csv(store, path: str) -> str:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ترم", "سال", "درس", "واحد", "نمره", "وضعیت"])
        for s in store.university.semesters:
            for c in s.courses:
                writer.writerow([s.name, s.year, c.name, c.credits,
                                 "" if c.grade is None else c.grade, c.status_label])
    return path
