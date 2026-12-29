"""صفحه داشبورد — نمای کلی همه بخش‌ها با KPI، نمودار و ددلاین‌ها."""
from __future__ import annotations

import datetime as _dt
import html

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidgetItem,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from ..core import models, jalali
from . import charts, theme
from .widgets import (
    AutoHeightList, DeadlineBadge, KpiCard, ProgressRing, SectionHeader, make_card,
)


def _fa(text) -> str:
    return jalali.to_persian_digits(str(text))


class DashboardPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.store = window.store
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(14)

        header = SectionHeader("📊 داشبورد", "نمای کلی پیشرفت، مطالعه و ددلاین‌ها")
        self.header = header
        outer.addWidget(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll = scroll
        content = QWidget()
        grid = QVBoxLayout(content)
        grid.setSpacing(14)

        # ---------------- ردیف KPI (در عرض کم به‌صورت خودکار ۲ ردیف ۳تایی)
        self.kpi_grid = QGridLayout()
        self.kpi_grid.setSpacing(14)
        self.kpi_progress = KpiCard("پیشرفت کل رودمپ فعال", "🎯")
        self.kpi_tasks = KpiCard("تسک‌های انجام‌شده", "✅", theme.GREEN)
        self.kpi_gpa = KpiCard("معدل کل", "🎓", theme.BLUE)
        self.kpi_study = KpiCard("مطالعه امروز", "⏱", theme.ORANGE)
        self.kpi_plan = KpiCard("برنامه امروز", "📅", theme.PINK)
        self.kpi_deadline = KpiCard("ددلاین‌های ۳۰ روز آینده", "⚠️", theme.RED)
        self._kpi_cards = [self.kpi_progress, self.kpi_tasks, self.kpi_gpa,
                           self.kpi_study, self.kpi_plan, self.kpi_deadline]
        self._kpi_cols = 0
        self._arrange_kpis(6)
        grid.addLayout(self.kpi_grid)

        # ---------------- ردیف نمودار + حلقه
        mid = QHBoxLayout()
        mid.setSpacing(14)

        phases_card, phases_lay = make_card()
        self.phase_chart = charts.make_canvas(6.2, 3.4)
        phases_lay.addWidget(self.phase_chart)
        mid.addWidget(phases_card, 3)

        ring_card, ring_lay = make_card()
        ring_lay.addStretch(1)
        self.ring = ProgressRing(size=150, thickness=12)
        self.ring_label = QLabel("—")
        self.ring_label.setObjectName("h2")
        self.ring_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ring_label.setWordWrap(True)
        ring_lay.addWidget(self.ring, alignment=Qt.AlignmentFlag.AlignCenter)
        ring_lay.addWidget(self.ring_label)
        self.donut = charts.make_canvas(4.6, 2.5)
        # بوم دونات در کارت بلند (هم‌ارتفاع با نمودار فازها) نباید کشیده شود؛
        # ارتفاع ثابت و وسط‌چین می‌شود تا حلقه و دونات روی هم فشرده و متعادل بمانند.
        self.donut.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.donut.setFixedHeight(190)
        ring_lay.addSpacing(6)
        ring_lay.addWidget(self.donut)
        ring_lay.addStretch(1)
        mid.addWidget(ring_card, 2)

        grid.addLayout(mid)

        # ---------------- ددلاین‌ها + ماموریت‌ها + هیت‌مپ
        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        dl_card, dl_lay = make_card()
        dl_lay.addWidget(QLabel("⏰ ددلاین‌های نزدیک"))
        self.deadline_list = AutoHeightList()
        self.deadline_list.setMinimumHeight(190)
        dl_lay.addWidget(self.deadline_list)
        bottom.addWidget(dl_card, 1)

        mission_card, mission_lay = make_card()
        mission_lay.addWidget(QLabel("🔁 ماموریت‌های امروز"))
        self.mission_list = AutoHeightList()
        self.mission_list.setMinimumHeight(190)
        self.mission_list.setWordWrap(True)
        mission_lay.addWidget(self.mission_list)
        bottom.addWidget(mission_card, 1)

        heat_card, heat_lay = make_card()
        self.heat_chart = charts.make_canvas(5.2, 2.6)
        heat_lay.addWidget(self.heat_chart)
        bottom.addWidget(heat_card, 1)

        grid.addLayout(bottom)
        grid.addStretch()

        scroll.setWidget(content)
        outer.addWidget(scroll)

    def _arrange_kpis(self, cols: int):
        """چیدمان KPIها: ۶ ستون در عرض کافی، ۳ ستون (۲ ردیف) در عرض کم."""
        if cols == self._kpi_cols:
            return
        self._kpi_cols = cols
        for card in self._kpi_cards:
            self.kpi_grid.removeWidget(card)
        for i, card in enumerate(self._kpi_cards):
            self.kpi_grid.addWidget(card, i // cols, i % cols)
        for col in range(6):
            self.kpi_grid.setColumnStretch(col, 1 if col < cols else 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # حداقل عرض لازم برای ۶ کارت در یک ردیف ≈ ۱۰۱۸px + حاشیه‌ها و اسکرول‌بار
        self._arrange_kpis(6 if self.width() >= 1100 else 3)

    # ------------------------------------------------------------ رفرش

    def refresh(self):
        st = self.store
        today = _dt.date.today()
        self.header.title_label.setText(f"📊 داشبورد — {jalali.format_jalali(today, with_weekday=True)}")

        # همگام‌سازی ماموریت‌ها با دوره جاری (روز/هفته/ماه)
        if st.sync_missions(today):
            st.save()

        # رودمپ فعال
        rm = st.active_roadmap()
        if rm:
            stats = rm.stats()
            self.kpi_progress.set_value(_fa(f"{stats['progress']:.0f}") + "٪")
            self.kpi_progress.setToolTip(
                f"{_fa(stats['done'])} از {_fa(stats['total'])} تسک انجام شده")
            self.kpi_tasks.set_value(f"{_fa(stats['done'])} / {_fa(stats['total'])}")
            self.kpi_tasks.setToolTip(rm.name)
            self.ring.set_progress(stats["progress"], rm.color)
            self.ring_label.setText(f"{rm.icon} {rm.name}")
            charts.barh_phases(
                self.phase_chart,
                [p.name for p in rm.phases],
                [p.progress() for p in rm.phases],
                [rm.color] * len(rm.phases),
            )
            charts.donut_status(self.donut, stats["done"], stats["in_progress"], stats["not_done"])
        else:
            self.kpi_progress.set_value("—")
            self.kpi_progress.setToolTip("")
            self.kpi_tasks.set_value("—")
            self.kpi_tasks.setToolTip("")
            self.ring.set_progress(0, theme.ACCENT_2)
            self.ring_label.setText("رودمپی ثبت نشده")
            charts.barh_phases(self.phase_chart, [], [])
            charts.donut_status(self.donut, 0, 0, 0)

        # معدل
        gpa = st.university.overall_gpa()
        self.kpi_gpa.set_value(
            jalali.to_persian_digits(f"{gpa:.2f}").replace(".", "٫") if gpa else "—")
        self.kpi_gpa.setToolTip(
            f"{_fa(st.university.total_passed_credits())} واحد گذرانده" if gpa else "نمره‌ای ثبت نشده")

        # مطالعه
        today_min = st.study_minutes_on(today)
        hours, mins = divmod(today_min, 60)
        self.kpi_study.set_value(_fa(f"{hours}:{mins:02d}") + " ساعت")
        try:
            goal = int(st.settings.get("daily_goal_minutes", 120))
        except (TypeError, ValueError):
            goal = 120
        self.kpi_study.setToolTip(f"هدف روزانه: {_fa(goal)} دقیقه")

        # برنامه امروز
        plan = st.planned_stats(today)
        self.kpi_plan.set_value(
            f"{_fa(plan['done'])} از {_fa(plan['total'])}" if plan["total"] else "—")
        plan_tip = (f"{_fa(plan['minutes'])} دقیقه برنامه‌ریزی‌شده" if plan["total"] else "")
        self.kpi_plan.setToolTip(plan_tip)
        self.kpi_plan.value_label.setToolTip(plan_tip)

        # ددلاین‌ها (دستی + فایل + تسک‌ها)
        self.deadline_list.clear()
        all_open = [d for d in st.all_deadlines() if not d["done"]]
        upcoming = [d for d in all_open if 0 <= (d["date"] - today).days <= 30]
        overdue = [d for d in all_open if (d["date"] - today).days < 0]
        overdue.sort(key=lambda d: d["date"], reverse=True)  # جدیدترین عقب‌افتاده‌ها اول
        self.kpi_deadline.set_value(_fa(len(upcoming)))
        tip = (f"{_fa(len(overdue))} ددلاین عقب‌افتاده هم داری" if overdue
               else "ددلاین بازی در ۳۰ روز آینده نداری")
        self.kpi_deadline.setToolTip(tip)
        self.kpi_deadline.value_label.setToolTip(tip)

        shown = overdue[:4] + upcoming
        shown = shown[:12]
        for d in shown:
            item = QListWidgetItem()
            widget = QWidget()
            # عنوان/زیرنویس بالا و برچسب وضعیت زیر آن؛ در کارت‌های باریک ۱۱۲۰
            # چیدمان افقی باعث شکستن کلمه‌به‌کلمه عنوان و بریدگی برچسب می‌شد.
            lay = QVBoxLayout(widget)
            lay.setContentsMargins(10, 6, 10, 6)
            lay.setSpacing(4)
            icon = {"manual": "✍️", "file": "📄", "task": "🗺"}.get(d["kind"], "⏰")
            if d["kind"] == "task":
                sub_raw = f"{d['source']} • {d['category']}" if d["category"] else d["source"]
            else:
                sub_raw = d["source"]
            title_raw = d["title"]
            if len(title_raw) > 60:
                title_raw = title_raw[:59] + "…"
            title = QLabel(
                f"{icon} <b>{html.escape(title_raw)}</b><br>"
                f"<span style='color:{theme.TEXT_DIM};font-size:10px'>{html.escape(sub_raw)}</span>")
            title.setTextFormat(Qt.TextFormat.RichText)
            title.setWordWrap(True)
            lay.addWidget(title)
            badge_row = QHBoxLayout()
            badge_row.setContentsMargins(0, 0, 0, 0)
            badge_row.setSpacing(0)
            badge = DeadlineBadge()
            label, kind = jalali.deadline_label(d["date"], today)
            badge.set_deadline(f"{label} • {jalali.format_jalali(d['date'])}", kind)
            badge_row.addWidget(badge)
            badge_row.addStretch(1)
            lay.addLayout(badge_row)
            self.deadline_list.add_widget_row(item, widget)
        if not shown:
            self.deadline_list.addItem("✅ ددلاین نزدیکی نداری")

        # ماموریت‌های امروز (همه ماموریت‌های دوره جاری)
        self.mission_list.clear()
        order = {models.REPEAT_DAILY: 0, models.REPEAT_WEEKLY: 1, models.REPEAT_MONTHLY: 2}
        missions = sorted(st.missions, key=lambda m: (m.done, order.get(m.repeat, 3)))
        for m in missions:
            mark = "✅" if m.done else "⬜"
            body = html.escape(m.title)
            if m.done:
                body = f"<s style='color:{theme.TEXT_DIM}'>{body}</s>"
            else:
                body = f"<b>{body}</b>"
            streak = (f"  <span style='color:{theme.ORANGE};font-weight:700'>🔥 {_fa(m.streak)}</span>"
                      if m.streak else "")
            period = {"روزانه": "روزانه", "هفتگی": "این هفته", "ماهانه": "این ماه"}.get(m.repeat, m.repeat)
            item = QListWidgetItem()
            row = QWidget()
            rlay = QHBoxLayout(row)
            rlay.setContentsMargins(10, 6, 10, 6)
            rlay.setSpacing(6)
            label = QLabel(
                f"{mark} {body}  <span style='color:{theme.TEXT_DIM};font-size:10px'>({period})</span>"
                f"{streak}")
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setWordWrap(True)
            rlay.addWidget(label, 1)
            self.mission_list.add_widget_row(item, row)
        if not missions:
            item = QListWidgetItem("ماموریتی ثبت نشده — از تب اهداف اضافه کن")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setSizeHint(QSize(0, 80))
            self.mission_list.addItem(item)

        # هیت‌مپ
        charts.heatmap_activity(self.heat_chart, st.activity_heatmap(30), 30)
