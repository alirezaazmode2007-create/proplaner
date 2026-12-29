# 🧭 پلنر حرفه‌ای — برنامه‌ریز رودمپ، تحصیل و اهداف

اپلیکیشن دسکتاپ PyQt6 با ۵ تم رنگی قابل انتخاب (تیره و روشن)، کاملاً راست‌به‌چپ، با تقویم شمسی، پومودورو و داشبورد تحلیلی.

## 💿 دانلود نسخه قابل نصب مک (Apple Silicon)

فایل نصب آماده در ریپو قرار دارد:

[دانلود PlannerPro-macOS-arm64.dmg](installer/PlannerPro-macOS-arm64.dmg)

بعد از دانلود، فایل DMG را باز کن و «پلنر حرفه‌ای» را به پوشه Applications بکش.

## 🚀 اجرا از سورس

> نام پوشه پروژه باید `pro_planner` باشد (چون پکیج پایتون با همین نام import می‌شود).

```bash
git clone <repo-url> pro_planner
cd pro_planner

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python main.py
```

پیش‌نیاز: Python 3.11+ و PyQt6 (در `requirements.txt`).

## 🍎 ساخت نسخه مک (`.app` و DMG نصب)

```bash
./packaging/build_macos.sh
```

- ابزارهای ساخت (`Pillow` و `PyInstaller`) در `requirements-build.txt` هستند و در صورت نبود خودکار نصب می‌شوند.
- خروجی: `dist/پلنر حرفه‌ای.app` و `dist/پلنر حرفه‌ای.dmg` (مخصوص Apple Silicon / arm64)
- آیکون برنامه از `icon.PNG` ساخته می‌شود (`assets/icon.icns` و `assets/icon.png`)
- نسخه نصب‌شده داده‌ها را در `~/Library/Application Support/PlannerProfessional` نگه می‌دارد؛ داده‌های شخصی داخل بسته اپ قرار داده نمی‌شوند و اولین اجرا با استور خالی شروع می‌شود.

## ✨ امکانات

| بخش | توضیح |
|---|---|
| 📊 داشبورد | KPI پیشرفت/معدل/مطالعه/برنامه امروز، نمودار فازها، دونات وضعیت‌ها، هیت‌مپ ۳۰ روزه، ددلاین‌های نزدیک و ماموریت‌های امروز |
| 📅 پلنر روزانه | برگه Daily Planner با ۳ هدف برتر، اولویت، حال‌وهوا، ۵ لیوان آب، کارهای امروز، زمان‌بندی ۰۶:۰۰ تا ۲۲:۰۰، یادداشت و مرور پایان روز + تقویم شمسی ۴۲ خانه‌ای هم‌تم، فعالیت‌های روز با اتصال به تسک رودمپ و کپی از دیروز |
| 🗓 پلنر ماهانه | برگه سبز برنامه‌ریزی ماهانه: جدول ۳۱ روز × ۱۰ اولویت پایه (با امکان افزودن/حذف موارد بیشتر و اسکرول هم‌زمان)، ۱۰ عادت و پیگیری، یادداشت‌ها، ناوبری ماه و خروجی PDF |
| 🗺 نقشه‌های راه | چند رودمپ همزمان با سوییچ سریع، درخت فاز/تسک، ادیتور کامل تسک (وضعیت، پیشرفت، ددلاین، دسته، یادداشت)، فیلتر و جستجو |
| 🎓 مسیر تحصیلی | ترم‌ها و دروس مطابق `university_data.json`، معدل وزنی هر ترم و کل، روند معدل، ایمپورت/اکسپورت |
| 🎯 اهداف و ماموریت | هدف‌گذاری با پیشرفت و تاریخ، ماموریت‌های روزانه/هفتگی/ماهانه با زنجیره 🔥، ثبت دستاوردها |
| ⚙️ تنظیمات | انتخاب تم رنگی (۵ تم: بنفش شبانه، آبی اقیانوس، سبز زمردی، مرجانی غروب، روز روشن)، پومودورو و هدف روزانه، خروجی گزارش PDF/CSV، بکاپ روزانه خودکار (۳۰ نسخه) و بازیابی، ریست کامل |
| ⏱ پومودورو | تایمر ۲۵/۵ در نوار کنار با انتخاب تسک فوکوس و ثبت خودکار دقیقه مطالعه |

## 💾 داده‌ها

- **حالت سورس:** `data/planner_store.json` — همه‌چیز در یک فایل ساخت‌یافته (پوشه `data/` در `.gitignore` است و در گیت‌هاب قرار نمی‌گیرد)
- **نسخه `.app`:** `~/Library/Application Support/PlannerProfessional/planner_store.json`
- **اولین اجرا (اختیاری):** اگر فایل‌های `ai_planner_data.json`، `migration_planner_data.json` و `university_data.json` کنار پروژه باشند، به‌طور خودکار Import می‌شوند (فایل‌های اصلی دست‌نخورده می‌مانند)
- **اکسپورت سازگار:** خروجی هر رودمپ دقیقاً در همان فرمت جیسون اصلی — round-trip بدون از دست دادن داده
- **ایمپورت دلخواه:** از صفحه رودمپ دکمه «📥 ایمپورت از جیسون» هر یک از سه فرمت را تشخیص می‌دهد
- نوشتن اتمیک + بکاپ خودکار روزانه در `backups/`

## 🧪 تست‌ها

```bash
./venv/bin/python tests/test_core.py
QT_QPA_PLATFORM=offscreen ./venv/bin/python tests/test_ui_offscreen.py
./venv/bin/python tests/screenshot.py
```

- تست‌ها فقط با داده‌های نمونه ساختگی در `tests/fixtures/` و پوشه‌های موقت کار می‌کنند و به داده‌های شخصی وابسته نیستند.
- خروجی اسکرین‌شات‌ها در پوشه `screenshots/` کنار پروژه ذخیره می‌شود.

## 🗂 ساختار

```
pro_planner/
├── main.py                  # نقطه اجرا + ایمپورت اولیه
├── requirements.txt         # وابستگی‌های اجرا
├── requirements-build.txt   # ابزارهای ساخت مک
├── icon.PNG                 # آیکون منبع
├── assets/                  # آیکون‌های ساخته‌شده و SVGهای تم
├── core/
│   ├── jalali.py            # تقویم شمسی بدون وابستگی
│   ├── models.py            # Task، Roadmap، Course، Semester، Goal، Mission، Achievement
│   └── store.py             # استور مرکزی، ایمپورت/اکسپورت، بکاپ
├── ui/
│   ├── theme.py             # پالت ۵ تم رنگی + QSS پویا
│   ├── widgets.py           # حلقه پیشرفت، KPI کارت، Toast، چیپ
│   ├── charts.py            # نمودارهای هماهنگ با تم
│   ├── main_window.py       # Sidebar ناوبری + System Tray یادآور
│   ├── dashboard_page.py    # داشبورد
│   ├── daily_plan_page.py   # برگه Daily Planner + تقویم شمسی هم‌تم
│   ├── monthly_plan_page.py # برگه پلنر ماهانه + خروجی PDF
│   ├── roadmap_page.py      # رودمپ چندگانه
│   ├── university_page.py   # دانشگاه
│   ├── goals_page.py        # اهداف/ماموریت/دستاورد
│   └── settings_page.py     # تنظیمات و بکاپ
├── features/
│   ├── pomodoro.py          # تایمر پومودورو
│   └── reports.py           # گزارش PDF/HTML راست‌به‌چپ و CSV
├── packaging/               # ساخت آیکون و نسخه مک (.app / DMG)
├── tests/
│   ├── fixtures/            # داده‌های نمونه ساختگی برای تست‌ها
│   ├── test_core.py
│   ├── test_ui_offscreen.py
│   └── screenshot.py
└── data/                    # (محلی و ignore شده) planner_store.json + backups/
```

## 🎨 تم‌های رنگی

از مسیر **تنظیمات ← تم و رنگ‌بندی** یکی از ۵ تم را انتخاب کن؛ تم بلافاصله روی همه صفحات (از جمله برگه پلنر ماهانه، برگه پلنر روزانه و تقویم آن و نمودارها) اعمال و در استور ذخیره می‌شود:

- بنفش شبانه (پیش‌فرض)
- آبی اقیانوس
- سبز زمردی
- مرجانی غروب
- روز روشن

## 📤 گزارش‌ها

در **تنظیمات** دکمه «📄 گزارش PDF» گزارش کامل چندصفحه‌ای A4 راست‌به‌چپ (خلاصه وضعیت، رودمپ فعال و تسک‌ها، ددلاین‌ها، دانشگاه، اهداف و دستاوردها) را با رنگ لهجه تم فعلی می‌سازد و باز می‌کند. از کد:

```python
from pro_planner.features import reports
reports.export_pdf_report(store, "report.pdf")     # گزارش چاپی PDF (راست‌به‌چپ، A4)
reports.export_html_report(store, "report.html")   # گزارش HTML (راست‌به‌چپ با SVG)
reports.export_tasks_csv(store, "tasks.csv")       # همه تسک‌ها (سازگار Excel فارسی)
reports.export_university_csv(store, "uni.csv")    # دروس و نمرات
```
