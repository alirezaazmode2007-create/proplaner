"""گزارش‌گیری — خروجی PDF/HTML راست‌به‌چپ و CSV."""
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


def _darken_hex(color: str, factor: float = 0.3) -> str:
    """تیره‌کردن رنگ HEX برای خوانایی بهتر روی کاغذ سفید."""
    h = str(color or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except (ValueError, IndexError):
        return "#17243a"
    k = max(0.0, min(1.0, 1.0 - float(factor)))
    return f"#{int(round(r * k)):02x}{int(round(g * k)):02x}{int(round(b * k)):02x}"


def _pdf_report_html(store, accent: str, accent2: str, family: str) -> str:
    """بدنه HTML گزارش چاپی روشن و راست‌به‌چپ برای تبدیل به PDF."""
    today = _dt.date.today()
    num_color = _darken_hex(accent, 0.2)
    heading_color = _darken_hex(accent2, 0.4)
    active = store.active_roadmap()
    stats = {"total": 0, "done": 0, "in_progress": 0, "not_done": 0, "progress": 0.0}
    total_done = total_all = 0
    if active:
        stats = active.stats()
        total_done = stats["done"]
        total_all = stats["total"]
    uni = store.university
    gpa = uni.overall_gpa()

    def fa_pct(value) -> str:
        return f"{_fa(int(round(float(value))))}٪"

    # --- کارت‌های خلاصه
    kpis = [
        (fa_pct(stats["progress"]), "پیشرفت رودمپ فعال"),
        (f"{_fa(total_done)} / {_fa(total_all)}", "تسک انجام‌شده (رودمپ فعال)"),
        (_fa_num(gpa) if gpa else "—", "معدل کل"),
        (_fa(uni.total_passed_credits()), "واحد گذرانده"),
    ]
    kpi_cells = "".join(
        f"""<td width="25%" align="center" bgcolor="#f1f6fa" style="padding:10px;">
              <div style="font-size:20pt; font-weight:800; color:{num_color};">{val}</div>
              <div style="font-size:8.5pt; color:#5c718a;">{label}</div>
            </td>""" for val, label in kpis)
    kpi_table = (f'<table width="100%" cellspacing="6" cellpadding="0">'
                 f'<tr>{kpi_cells}</tr></table>')

    # --- بخش رودمپ فعال
    if active:
        phase_rows = ""
        for phase in active.phases:
            pct = max(0.0, min(100.0, float(phase.progress())))
            color = active.color or accent
            if pct <= 0:
                bar = (f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
                       f'<td bgcolor="#e6edf3" height="10">&nbsp;</td></tr></table>')
            elif pct >= 100:
                bar = (f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
                       f'<td bgcolor="{color}" height="10">&nbsp;</td></tr></table>')
            else:
                bar = (f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
                       f'<td width="{pct:.0f}%" bgcolor="{color}" height="10">&nbsp;</td>'
                       f'<td width="{100 - pct:.0f}%" bgcolor="#e6edf3" height="10">&nbsp;</td>'
                       f'</tr></table>')
            phase_rows += (
                f'<tr>'
                f'<td width="34%" style="padding:3px 0;">{html.escape(phase.name)}</td>'
                f'<td width="54%" style="padding:3px 8px;">{bar}</td>'
                f'<td width="12%" align="left" style="padding:3px 0;">{fa_pct(pct)}</td>'
                f'</tr>')
        phases_html = (
            f'<table width="100%" cellspacing="0" cellpadding="0">{phase_rows}</table>'
            if phase_rows else '<p style="color:#7c8a9c;">فازی ثبت نشده</p>')

        task_rows = ""
        idx = 0
        for phase in active.phases:
            for task in phase.tasks:
                bg = "#ffffff" if idx % 2 == 0 else "#f7fafc"
                idx += 1
                status_fa = models.STATUS_LABELS.get(task.status, task.status)
                status_color = {
                    models.STATUS_DONE: "#15803d",
                    models.STATUS_IN_PROGRESS: "#b45309",
                }.get(task.status, "#6b7a8f")
                deadline = (jalali.format_jalali(task.deadline)
                            if task.deadline else "—")
                task_rows += (
                    f'<tr bgcolor="{bg}">'
                    f'<td style="padding:5px 6px;">{html.escape(phase.name)}</td>'
                    f'<td style="padding:5px 6px;">{html.escape(task.activity)}</td>'
                    f'<td style="padding:5px 6px;"><font color="{status_color}">'
                    f'{html.escape(status_fa)}</font></td>'
                    f'<td style="padding:5px 6px;">{fa_pct(task.effective_progress())}</td>'
                    f'<td style="padding:5px 6px;">{deadline}</td>'
                    f'</tr>')
        if not task_rows:
            task_rows = ('<tr><td colspan="5" align="center" style="padding:8px; '
                         'color:#7c8a9c;">تسکی ثبت نشده</td></tr>')
        task_table = (
            '<table width="100%" cellspacing="0" cellpadding="0">'
            '<tr bgcolor="#e8eef4">'
            '<td width="19%" style="padding:6px;"><b>فاز</b></td>'
            '<td width="37%" style="padding:6px;"><b>فعالیت</b></td>'
            '<td width="14%" style="padding:6px;"><b>وضعیت</b></td>'
            '<td width="10%" style="padding:6px;"><b>پیشرفت</b></td>'
            '<td width="20%" style="padding:6px;"><b>ددلاین</b></td>'
            f'</tr>{task_rows}</table>')
        rm_html = f"""
<h2 style="color:{heading_color}; font-size:14pt;">رودمپ: {html.escape(active.name)}</h2>
<p style="font-size:11pt; margin:2px 0 8px 0;">
  <b>پیشرفت کل: {fa_pct(stats['progress'])}</b>
  — {_fa(stats['done'])} از {_fa(stats['total'])} تسک انجام‌شده
</p>
{phases_html}
<p style="margin-top:10px; font-size:11pt;"><b>تسک‌ها</b></p>
{task_table}
"""
    else:
        rm_html = f"""
<h2 style="color:{heading_color}; font-size:14pt;">رودمپ فعال</h2>
<p style="background-color:#f1f6fa; padding:10px;">رودمپی ثبت نشده است</p>
"""

    # --- ددلاین‌های پیش‌رو (امروز تا ۳۰ روز آینده) + عقب‌افتاده‌ها
    upcoming_all = store.upcoming_deadlines(30)
    upcoming = [x for x in upcoming_all if 0 <= x[2] <= 30]
    overdue = [x for x in upcoming_all if x[2] < 0]
    dl_items = []
    for task, rm_name, days in overdue[:10]:
        dl_items.append(
            f'<p style="margin:3px 0;">• {html.escape(task.activity)} '
            f'<font color="#b91c1c">عقب‌افتاده ({_fa(abs(days))} روز) — '
            f'{html.escape(rm_name)}</font></p>')
    for task, rm_name, days in upcoming[:10]:
        when = "امروز" if days == 0 else f"{_fa(days)} روز دیگر"
        dl_items.append(
            f'<p style="margin:3px 0;">• {html.escape(task.activity)} '
            f'<font color="#b45309">{when} — {html.escape(rm_name)}</font></p>')
    dl_heading = "ددلاین‌های ۳۰ روز آینده" + (
        f" و {_fa(len(overdue))} عقب‌افتاده" if overdue else "")
    dl_html = "".join(dl_items) or \
        '<p style="color:#6b7a8f;">ددلاینی در پیش نیست</p>'

    # --- دانشگاه
    uni_rows = ""
    idx = 0
    for semester in uni.semesters:
        for course in semester.courses:
            bg = "#ffffff" if idx % 2 == 0 else "#f7fafc"
            idx += 1
            grade = "—" if not course.has_grade else _fa_num(course.grade or 0)
            color = "#15803d" if course.is_passed else (
                "#b91c1c" if course.is_failed else "#6b7a8f")
            uni_rows += (
                f'<tr bgcolor="{bg}">'
                f'<td style="padding:5px 6px;">{html.escape(semester.name)}</td>'
                f'<td style="padding:5px 6px;">{html.escape(course.name)}</td>'
                f'<td style="padding:5px 6px;">{_fa(course.credits)}</td>'
                f'<td style="padding:5px 6px;">{grade}</td>'
                f'<td style="padding:5px 6px;"><font color="{color}">'
                f'{html.escape(course.status_label)}</font></td>'
                f'</tr>')
    if not uni_rows:
        uni_rows = ('<tr><td colspan="5" align="center" style="padding:8px; '
                    'color:#7c8a9c;">درسی ثبت نشده</td></tr>')
    uni_table = (
        '<table width="100%" cellspacing="0" cellpadding="0">'
        '<tr bgcolor="#e8eef4">'
        '<td width="22%" style="padding:6px;"><b>ترم</b></td>'
        '<td width="36%" style="padding:6px;"><b>درس</b></td>'
        '<td width="10%" style="padding:6px;"><b>واحد</b></td>'
        '<td width="12%" style="padding:6px;"><b>نمره</b></td>'
        '<td width="20%" style="padding:6px;"><b>وضعیت</b></td>'
        f'</tr>{uni_rows}</table>')

    # --- اهداف و دستاوردها
    goal_lines = []
    for goal in store.goals:
        extra = " — انجام شد" if goal.done else ""
        target = (f" — {jalali.format_jalali(goal.target_date)}"
                  if goal.target_date else "")
        goal_lines.append(
            f'<p style="margin:3px 0;">• <b>{html.escape(goal.title)}</b> — '
            f'{_fa(goal.progress_pct)}٪{extra}{target}</p>')
    goals_html = "".join(goal_lines) or \
        '<p style="color:#6b7a8f;">ثبت نشده</p>'

    ach_lines = []
    for ach in store.achievements:
        when = (jalali.format_jalali(ach.date, with_weekday=True)
                if ach.date else "—")
        ach_lines.append(
            f'<p style="margin:3px 0;">• <b>{html.escape(ach.title)}</b> — {when}</p>')
    ach_html = "".join(ach_lines) or \
        '<p style="color:#6b7a8f;">ثبت نشده</p>'

    gpa_text = _fa_num(gpa) if gpa else "—"
    title_date = jalali.format_jalali(today, with_weekday=True)
    return f"""<!DOCTYPE html>
<html dir="rtl" lang="fa"><head><meta charset="utf-8"><style>
body {{ font-family: '{family}'; font-size: 10.5pt; color: #1f2937; }}
h2 {{ margin-top: 14px; margin-bottom: 4px; }}
p {{ margin: 4px 0; }}
</style></head><body dir="rtl">
<table width="100%" cellspacing="0" cellpadding="0" bgcolor="#17243a">
  <tr><td style="padding:16px 18px;">
    <div style="font-size:21pt; font-weight:800; color:#ffffff;">گزارش پلنر حرفه‌ای</div>
    <div style="font-size:9.5pt; color:#c2cedf; margin-top:4px;">{title_date}</div>
  </td></tr>
</table>
<p style="margin:6px 0;"></p>
{kpi_table}

{rm_html}

<h2 style="color:{heading_color}; font-size:14pt;">{dl_heading}</h2>
{dl_html}

<h2 style="color:{heading_color}; font-size:14pt;">وضعیت دانشگاه (معدل {gpa_text})</h2>
{uni_table}

<h2 style="color:{heading_color}; font-size:14pt;">هدف‌ها</h2>
{goals_html}

<h2 style="color:{heading_color}; font-size:14pt;">دستاوردها</h2>
{ach_html}
</body></html>"""


def _pick_report_font() -> str:
    """انتخاب بهترین فونت فارسی نصب‌شده روی سیستم برای گزارش PDF."""
    from PyQt6.QtGui import QFontDatabase
    available = set(QFontDatabase.families())
    for candidate in ("Vazirmatn", "IRANSans", "IRANSansX", "Tahoma", "Arial",
                      "DejaVu Sans", "Noto Sans Arabic"):
        if candidate in available:
            return candidate
    return "Tahoma"


def export_pdf_report(store, path: str, accent: str = "#1f8a8a",
                      accent2: str = "#17243a") -> str:
    """ساخت گزارش کامل PDF (A4 عمودی، راست‌به‌چپ، چندصفحه‌ای) از داده‌های استور."""
    # ایمپورت تنبل PyQt تا هسته/تست‌های غیررسمی به Qt وابسته نشوند
    from PyQt6.QtCore import QMarginsF, QRectF, QSizeF, Qt
    from PyQt6.QtGui import (
        QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QTextDocument,
    )

    accent = accent or "#1f8a8a"
    accent2 = accent2 or "#17243a"
    family = _pick_report_font()
    body_html = _pdf_report_html(store, accent, accent2, family)

    writer = QPdfWriter(path)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageOrientation(QPageLayout.Orientation.Portrait)
    writer.setPageMargins(QMarginsF(12, 12, 12, 12), QPageLayout.Unit.Millimeter)
    writer.setResolution(150)
    writer.setTitle("گزارش پلنر حرفه‌ای")

    w = float(writer.width())
    h = float(writer.height())
    footer_h = 42.0
    page_h = max(1.0, h - footer_h)

    doc = QTextDocument()
    doc.setDocumentMargin(0)
    doc.setDefaultFont(QFont(family, 10))
    doc.setHtml(body_html)
    doc.setTextWidth(w)
    doc.setPageSize(QSizeF(w, page_h))
    pages = max(1, doc.pageCount())

    today = _dt.date.today()
    brand_text = f"تولیدشده توسط پلنر حرفه‌ای — {jalali.format_jalali(today)}"
    footer_font = QFont(family, 8)
    painter = QPainter(writer)
    if not painter.isActive():
        raise RuntimeError("امکان ایجاد فایل PDF وجود ندارد")
    for page in range(pages):
        if page > 0:
            writer.newPage()
        painter.save()
        painter.setClipRect(QRectF(0, 0, w, page_h))
        painter.translate(0, -page * page_h)
        doc.drawContents(painter, QRectF(0, page * page_h, w, page_h))
        painter.restore()

        # خط جداکننده و پابرگ (برند + شماره صفحه)
        painter.setPen(QColor("#d5dee7"))
        painter.drawLine(QRectF(0, h - footer_h + 6, w, 0).topLeft(),
                         QRectF(0, h - footer_h + 6, w, 0).topRight())
        painter.setFont(footer_font)
        painter.setPen(QColor("#7c8a9c"))
        footer_rect = QRectF(0, h - footer_h + 10, w, footer_h - 14)
        painter.drawText(
            footer_rect,
            int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            brand_text)
        page_text = (f"صفحه {_fa(page + 1)} از {_fa(pages)}")
        painter.drawText(
            footer_rect,
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            page_text)
    painter.end()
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
