<p align="center">
  <a href="https://github.com/bitbyali/AI-Network-Guardian" target="_blank" rel="noopener noreferrer">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./docs/screenshots/logo-dark.svg">
      <img width="160" height="160" src="./docs/screenshots/logo-light.svg" alt="لوگوی AI Network Guardian">
    </picture>
  </a>
</p>

<h1 align="center">🛡️ AI Network Guardian</h1>

<p align="center" dir="rtl">
    <strong>سامانه پایش زنده، بدون لاگ (Zero-Log) و گزارش‌گیری هوشمند قطعی و منابع برای سرورهای PasarGuard، VPN و لینوکس</strong>
</p>

---

<br/>
<p align="center">
    <a href="https://www.python.org/" target="_blank">
        <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" />
    </a>
    <a href="https://fastapi.tiangolo.com/" target="_blank">
        <img src="https://img.shields.io/badge/FastAPI-Async-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
    </a>
    <a href="https://www.timescale.com/" target="_blank">
        <img src="https://img.shields.io/badge/TimescaleDB-PG16-FDB515?style=flat-square&logo=postgresql&logoColor=black" alt="TimescaleDB" />
    </a>
    <a href="./docs/SECURITY.md" target="_blank">
        <img src="https://img.shields.io/badge/privacy-strict%20zero--log-10B981?style=flat-square&logo=shield&logoColor=white" alt="Strict Zero-Log" />
    </a>
    <a href="https://github.com/bitbyali/AI-Network-Guardian/blob/main/LICENSE" target="_blank">
        <img src="https://img.shields.io/github/license/bitbyali/AI-Network-Guardian?style=flat-square" alt="License" />
    </a>
    <a href="https://github.com/bitbyali/AI-Network-Guardian" target="_blank">
        <img src="https://img.shields.io/github/stars/bitbyali/AI-Network-Guardian?style=social" alt="GitHub Stars" />
    </a>
</p>

<p align="center">
  <a href="./README.md">🇺🇸 English</a>
   /
  <a href="./README-fa.md">🇮🇷 فارسی</a>
</p>

<p align="center">
  <a href="https://github.com/bitbyali/AI-Network-Guardian" target="_blank" rel="noopener noreferrer">
    <img src="./docs/screenshots/dashboard-preview.svg" alt="پیش‌نمایش داشبورد AI Network Guardian" width="600" height="auto">
  </a>
</p>

<div dir="rtl" align="right">

## 📋 فهرست مطالب

- [📖 معرفی سامانه](#-معرفی-سامانه)
- [✨ قابلیت‌های کلیدی](#-قابلیتهای-کلیدی)
- [🧱 استک فنی](#-استک-فنی)
- [📂 ساختار پروژه](#-ساختار-پروژه)
- [🔌 مسیرهای API](#-مسیرهای-api)
- [🖥️ صفحات داشبورد](#-صفحات-داشبورد)
- [🚀 راهنمای نصب سریع](#-راهنمای-نصب-سریع)
- [🔐 نکات امنیتی](#-نکات-امنیتی)
- [📚 مستندات](#-مستندات)

---

# 📖 معرفی سامانه

**AI Network Guardian** (نگهبان هوشمند شبکه) یک پلتفرم امنیتی، سبک و سطح پروداکشن برای پایش لحظه‌ای سلامت سرورها، ثبت خودکار بازه‌های قطعی و تحلیل مصرف منابع است که به‌طور اختصاصی برای زیرساخت‌های **PasarGuard**، **Xray**، **WireGuard**، **OpenVPN** و سرورهای **لینوکس** طراحی شده است. این سامانه با تکیه بر **FastAPI**، **PostgreSQL 16 + TimescaleDB**، **Redis 7** و **React 18**، بدون کوچک‌ترین نقض حریم خصوصی کاربران (**Strict Zero-Log**)، وضعیت ناوگان سرورها را به‌صورت زنده نمایش می‌دهد.

---

# ✨ قابلیت‌های کلیدی

**🛡️ امنیت ذاتی و حریم خصوصی کامل (Strict Zero-Log)**
- **تضمین کامل Zero-Log:** هیچ‌گونه آدرس IP کاربران VPN، درخواست‌های DNS، جدول سوکت‌ها، متادیتای ترافیک یا محتوای بسته‌ها هرگز جمع‌آوری، لاگ یا ذخیره نمی‌شود (`extra="forbid"` در اسکیمای بک‌اند و `access_log off` در Nginx).
- **ایجنت کم‌دسترسی (`بدون root`، `بدون Scapy`، `بدون CAP_NET_RAW`):** اجرا تحت کاربر سیستمی محدود `ainguard-agent` با سندباکس سخت‌گیرانه `systemd` (`NoNewPrivileges=true` و `ProtectSystem=strict`)؛ جمع‌آوری صرفاً شاخص‌های کلان سیستم‌عامل (`CPU`، `Load`، `RAM`، `Disk`، `Uptime`)، نرخ ترافیک کل اینترفیس (`RX/TX Bps & PPS`) و وضعیت سرویس‌های مجاز `systemd`.
- **احراز هویت ضدتزریق ایجنت با `HMAC-SHA256`:** رمزنگاری کلید مشتق‌شده هر نود در دیتابیس با `AES-256-GCM`، بررسی پنجره زمانی `±60s`، جلوگیری از حملات Replay با کش `Nonce` در Redis و بافر حلقوی `500` نمونه‌ای هنگام قطعی موقت ارتباط.
- **نشست‌های امن اپراتور و لاگ ممیزی تغییرناپذیر:** هش گذرواژه با `Argon2id`، کوکی‌های امن `HttpOnly` + `SameSite=Strict`، محافظت کامل `X-CSRF-Token`، کنترل دسترسی نقش‌محور (`admin`، `operator`، `viewer`) و جدول تغییرناپذیر `audit_logs` محافظت‌شده با تریگر PostgreSQL.

**📊 تله‌متری زنده و گزارش‌گیری هوشمند ناوگان**
- **استریم زنده SSE:** نمایش لحظه‌ای مصرف منابع و ترافیک سرورها از طریق Redis Pub/Sub و پراکسی بدون بافر Nginx (`/api/v1/stream/events`).
- **تحلیل سری زمانی ۳۰ روزه با TimescaleDB:** نمودارهای چندبازه (`۱۵ دقیقه` تا **`۳۰ روز`** با دقت‌های `10s`, `1m`, `5m`, `1h`, `6h`, `1d`) برای پردازنده، رم، دیسک و شبکه، محاسبه میانگین ترافیک ساعتی، روزانه و ۳۰ روزه هر نود، فشرده‌سازی خودکار ۷روزه و **نگهداری کامل ۳۰روزه داده‌ها** روی سرور اصلی.
- **ثبت خودکار قطعی‌ها و بیشینه مصرف منابع:** پایشگر پس‌زمینه (Heartbeat Watchdog) به‌صورت خودکار بازه‌های آفلاین شدن سرورها (`server_outage_windows`) و بیشترین مصرف ثبت‌شده هر سرور (`server_resource_max`) را به همراه زمان عبور از آستانه (`۹۰٪` پردازنده/حافظه/دیسک و جهش `۱.۵ برابری` ترافیک شبکه نسبت به میانگین ۶۰ دقیقه) ثبت می‌کند.
- **مرکز گزارش‌گیری تحلیلی و خروجی‌های چندفرمتی:** فیلتر بازه زمانی (`۱ ساعت` تا `۳۰ روز`) و سرور، خلاصه وضعیت به زبان ساده، محاسبه درصد پایداری (**SLA Uptime %**) و کل حجم ترافیک دانلود/آپلود (`GB`/`TB`)، نمودارهای مقایسه‌ای سرورها، خروجی اکسل ۴ برگی راست‌به‌چپ (**`.xlsx`**)، فایل **CSV فارسی (با BOM)**، نسخه چاپی **PDF** و گزارش دوحالته تلگرام (**متن مدیریتی خوانا + JSON ربات**).
- **مصرف بهینه و فوق‌سبک منابع:** تیونینگ کامل PostgreSQL/TimescaleDB، Redis، کانکشن‌پول SQLAlchemy و ایجنت که کل استک ۵ کانتینری پنل را با حدود **`123 MiB` رم** و کمتر از `1.5%` پردازنده اجرا می‌کند.

**🌐 رابط کاربری دوزبانه و نصب تعاملی یک‌خطی**
- **پشتیبانی بومی فارسی و انگلیسی:** رابط Dark-Luxury با فونت `Vazirmatn`، چیدمان کامل `RTL`/`LTR`، تقویم شمسی جلالی و منوی واکنش‌گرای دسکتاپ و موبایل.
- **مدیر نصب تعاملی (`scripts/install.sh`):** نصب خودکار پیش‌نیازها (Docker و Compose)، راه‌اندازی با دامنه و گواهی رایگان Let's Encrypt SSL (یا حالت IP)، بروزرسانی بدون حذف دیتابیس و ثبت و نصب خودکار ایجنت مانیتورینگ.

---

# 🧱 استک فنی

| لایه | فناوری |
|------|--------|
| فرانت‌اند | React 18, TypeScript, Vite, Tailwind CSS, `i18next`, Recharts, Framer Motion, TanStack Query |
| بک‌اند | Python 3.11+, FastAPI (async), Pydantic v2, SQLAlchemy 2.0 (`asyncpg`), Alembic |
| دیتابیس | PostgreSQL 16 + TimescaleDB (هیپرتیبل، `time_bucket`، فشرده‌سازی ۷روزه، نگهداری ۳۰روزه) |
| کش و جریان زنده | Redis 7 (محدودیت نرخ ورود، کش ضدتکرار Nonce، انتشار رویدادهای SSE) |
| ایجنت مانیتورینگ | پکیج مستقل پایتون (`psutil`, `httpx`, `pydantic`) + سرویس امن `systemd` |
| زیرساخت و لبه شبکه | Docker, Docker Compose, Nginx غیرریشه (`UID 101`، TLS 1.3، HSTS، CSP، پشتیبانی SSE) |

---

# 📂 ساختار پروژه

```text
ai-network-guardian/
├── GEMINI.md                   # اصول مهندسی و الزامات امنیتی پروژه
├── README.md                   # مستندات انگلیسی
├── README-fa.md                # مستندات فارسی
├── .env.example                # الگوی متغیرهای محیطی
├── docker-compose.yml          # استک ایزوله: Nginx, Backend, Migrate, Frontend, TimescaleDB, Redis
├── docker-compose.dev.yml      # تنظیمات توسعه محلی (بایند لوپ‌بک دیتابیس و Redis)
├── docker-compose.prod.yml     # تنظیمات پروداکشن HTTPS (TLS 1.3 روی پورت‌های 80 و 443)
├── backend/
│   ├── app/
│   │   ├── api/v1/             # health, auth, servers, ingest, metrics, reporting, sse
│   │   ├── core/               # config, security, hmac_auth, rate_limit, audit, anonymizer
│   │   ├── db/                 # اتصال async دیتابیس و مایگریشن‌های Alembic (0001 تا 0009)
│   │   ├── models/             # مدل‌های ORM: user, server, metric, reporting, audit_log
│   │   ├── schemas/            # اسکیماهای Pydantic v2: auth, server, metric, reporting
│   │   ├── cli.py              # ساخت و همگام‌سازی خودکار اکانت ادمین از روی .env
│   │   └── main.py             # هسته FastAPI، میان‌افزار CSRF و پایشگر خودکار قطعی نودها
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── tests/                  # تست‌های احراز هویت، RBAC، CSRF، دریافت HMAC و گزارش‌گیری
├── agent/
│   ├── ainguard_agent/         # کالکتورهای سیستم/شبکه/سرویس، امضاگر HMAC، بافر حافظه و شبیه‌ساز
│   ├── systemd/                # فایل سرویس سخت‌سازی‌شده ainguard-agent.service
│   ├── pyproject.toml
│   └── tests/                  # تست‌های Zero-Log، بافر و ارسال سرتاسری
├── frontend/
│   ├── src/
│   │   ├── components/         # AppShell, MobileDrawer, TopBar, LuxuryCard, SecretVaultModal, نمودارهای RTL-safe
│   │   ├── hooks/              # هوک‌های احراز هویت کوکی، جریان زنده SSE و کوئری‌های سرور/گزارش
│   │   ├── i18n/               # فایل‌های ترجمه en.json و fa.json و فرمت‌کننده‌های تاریخ شمسی و پهنای باند
│   │   ├── lib/                # کلاینت امن API، موتور خروجی اکسل/CSV/تلگرام، مدیریت جهت RTL/LTR و تایپ‌ها
│   │   └── pages/              # LoginPage, OverviewPage, ServersPage, ServerDetailsPage, ReportsPage, SettingsPage
│   ├── Dockerfile
│   └── package.json
├── ml/                         # پایپ‌لاین‌های آفلاین ارزیابی و بنچمارک مصنوعی
├── deploy/
│   └── nginx/                  # کانفیگ‌های امن Nginx غیرریشه (dev، prod TLS 1.3 و SPA)
├── docs/                       # مستندات معماری، امنیت و استقرار ایجنت
└── scripts/
    ├── install.sh              # مدیر نصب تعاملی همه‌کاره (پنل، آپدیت، SSL/Certbot، ایجنت نود)
    ├── install-panel.sh        # اسکریپت مستقل نصب پنل
    └── install-node.sh         # اسکریپت مستقل نصب ایجنت روی نودهای لینوکس و VPN
```

---

# 🔌 مسیرهای API

تمامی مسیرها با پیشوند `/api/v1` ارائه می‌شوند:

| متد و مسیر | کاربرد | سطح دسترسی |
|------------|--------|------------|
| `GET /api/v1/health` | بررسی سلامت دیتابیس و Redis | عمومی |
| `POST /api/v1/auth/login` | ورود اپراتور و صدور کوکی‌های `HttpOnly` + `CSRF` | عمومی (با محدودیت نرخ) |
| `POST /api/v1/auth/refresh` | تمدید نشست با چرخش تک‌مصرف توکن | کوکی Refresh + CSRF |
| `POST /api/v1/auth/logout` | ابطال توکن و پاک‌سازی کوکی‌ها | کوکی Access + CSRF |
| `GET /api/v1/auth/me` | دریافت مشخصات و نقش اپراتور جاری | کوکی Access |
| `GET /api/v1/servers` | فهرست سرورهای تحت پایش | نقش‌های `admin`, `operator`, `viewer` |
| `POST /api/v1/servers` | ثبت سرور جدید و دریافت توکن یک‌بارمصرف `agk_` | نقش `admin` + CSRF |
| `GET /api/v1/servers/{server_id}` | جزئیات یک سرور مشخص | نقش‌های `admin`, `operator`, `viewer` |
| `POST /api/v1/servers/{server_id}/rotate-secret` | چرخش کلید HMAC ایجنت | نقش `admin` + CSRF |
| `DELETE /api/v1/servers/{server_id}` | حذف کامل سرور و تاریخچه متریک‌های آن از پنل | نقش `admin` + CSRF |
| `GET /api/v1/servers/fleet/metrics` | سری زمانی تجمیعی کل ناوگان (تا ۳۰ روز) | نقش‌های `admin`, `operator`, `viewer` |
| `GET /api/v1/servers/{server_id}/metrics` | داده‌های سری زمانی هر سرور (`10s` تا `1d` برای ۳۰ روز) | نقش‌های `admin`, `operator`, `viewer` |
| `POST /api/v1/ingest/metrics` | دریافت تله‌متری امضاشده از ایجنت (`202 Accepted`) | امضای `HMAC-SHA256` ایجنت |
| `GET /api/v1/reports/summary` | گزارش تحلیلی SLA، حجم ترافیک، بار منابع و قطعی‌ها به تفکیک بازه و سرور (تا ۳۰ روز) | نقش‌های `admin`, `operator`, `viewer` |
| `GET /api/v1/reports/outages` | فهرست بازه‌های قطعی ثبت‌شده سرورها | نقش‌های `admin`, `operator`, `viewer` |
| `GET /api/v1/reports/resource-maxima` | بیشینه مصرف CPU، RAM، دیسک و ترافیک شبکه | نقش‌های `admin`, `operator`, `viewer` |
| `GET /api/v1/reports/telegram/fleet-health` | گزارش جامع سلامت ناوگان برای ربات تلگرام | نقش‌های `admin`, `operator`, `viewer` |
| `GET /api/v1/reports/telegram/outages` | گزارش ساختاریافته قطعی‌ها برای ربات تلگرام | نقش‌های `admin`, `operator`, `viewer` |
| `GET /api/v1/reports/telegram/resource-maxima` | گزارش بیشینه منابع برای ربات تلگرام | نقش‌های `admin`, `operator`, `viewer` |
| `GET /api/v1/stream/events` | جریان زنده Server-Sent Events | کوکی Access |

---

# 🖥️ صفحات داشبورد

| صفحه | فایل کامپوننت | امکانات کلیدی |
|------|---------------|---------------|
| ورود | `LoginPage.tsx` | احراز هویت امن اپراتور، تغییر آنی زبان فارسی/انگلیسی |
| نمای کلی فرماندهی | `OverviewPage.tsx` | آمار آنلاین بودن ناوگان، پهنای باند کل، نمودار و فید زنده SSE |
| سرورهای تحت پایش | `ServersPage.tsx` | کارت‌های متریک هر سرور (CPU/RAM/Disk و ترافیک لحظه‌ای/ساعتی/روزانه/۳۰روزه)، ثبت نود، چرخش کلید و حذف سرور |
| جزئیات سرور | `ServerDetailsPage.tsx` | نمودارهای تاریخی چندبازه (`۱۵ دقیقه` تا `۳۰ روز`) مصرف منابع و ترافیک شبکه، سرویس‌های مجاز `systemd` |
| گزارش‌ها | `ReportsPage.tsx` | فیلتر بازه/سرور، خلاصه وضعیت به زبان ساده، آپتایم SLA، حجم ترافیک، نمودار مقایسه سرورها و خروجی اکسل (`.xlsx`)، CSV، PDF و تلگرام |
| تنظیمات امنیتی | `SettingsPage.tsx` | پروفایل نقش اپراتور، پیش‌نمایش تاریخ شمسی جلالی و وضعیت الزامات امنیتی |

---

# 🚀 راهنمای نصب سریع

## روش اول — اسکریپت تعاملی یک‌خطی (پیشنهادی)

روی سرور لینوکس (Ubuntu / Debian) دستور زیر را اجرا کنید:

```bash
curl -fsSL https://raw.githubusercontent.com/bitbyali/AI-Network-Guardian/main/scripts/install.sh -o install.sh && bash install.sh
```

قابلیت‌های منوی تعاملی `install.sh`:
1. **نصب کامل پنل (`Install Fresh Panel`):** نصب خودکار Docker و Compose در صورت نبودن، پرسیدن روش دسترسی (**دامنه با SSL** یا **IP**)، دریافت نام کاربری و گذرواژه ادمین، تولید کلیدهای تصادفی ۲۵۶بیتی در `.env` (`chmod 600`)، دریافت و تنظیم خودکار گواهی Let's Encrypt با مالکیت امن `101:101` برای Nginx غیرریشه، و امکان ثبت و نصب خودکار ایجنت مانیتورینگ روی همین سرور.
2. **بروزرسانی پنل (`Update Existing Panel`):** دریافت آخرین تغییرات مخزن و بازسازی کانتینرها **بدون پاک شدن اطلاعات دیتابیس**.
3. **تنظیمات گواهی SSL (`Certificate Settings`):** صدور، تمدید یا تغییر دامنه گواهی HTTPS.
4. **نصب ایجنت مانیتورینگ (`Install Monitoring Agent`):** نصب فوق‌سبک ایجنت روی نودها (**بدون نیاز به Docker روی سرور نود**)؛ با قابلیت ثبت کاملاً خودکار نود از طریق نام کاربری/رمز ادمین پنل یا وارد کردن دستی `UUID` و توکن `agk_`.
5. **حذف کامل و پاک‌سازی وابستگی‌ها (`Complete Uninstall`):** حذف کامل ایجنت، کانتینرها، والیوم‌های دیتابیس، ایمیج‌ها، پوشه پروژه و در صورت تمایل پکیج‌های نصبی.

## روش دوم — نصب ایجنت روی سایر نودهای VPN / PasarGuard

روی هر سرور لینوکسی دیگر که می‌خواهید به پنل اصلی متصل شود:

```bash
curl -fsSL https://raw.githubusercontent.com/bitbyali/AI-Network-Guardian/main/scripts/install-node.sh -o install-node.sh && sudo bash install-node.sh
```

آدرس پنل اصلی (`https://your-panel-domain.com`) را وارد کنید؛ در مرحله `Server UUID` می‌توانید فقط کلید **`Enter`** را بزنید و با نام کاربری و رمز ادمین پنل، نود را کاملاً خودکار ثبت و فعال نمایید (یا از بخش **سرورهای تحت پایش ← ثبت سرور جدید** مقادیر `UUID` و توکن `agk_...` را کپی کنید). برای حذف کامل ایجنت روی نود نیز دستور `sudo bash install-node.sh --uninstall` در دسترس است.

---

# 🔐 نکات امنیتی

1. **محافظت از `.env`:** فایل `.env` همیشه با دسترسی `0600` نگهداری می‌شود و هرگز نباید در Git کامیت شود.
2. **تغییر رمز ادمین:** هر زمان می‌توانید مقادیر `ADMIN_USERNAME` و `ADMIN_PASSWORD` را داخل `.env` ویرایش کرده و با اجرای `docker compose up -d` به‌صورت خودکار همگام‌سازی کنید.
3. **اجبار HTTPS در محیط عملیاتی:** برای اتصال ایجنت‌های راه‌دور از بستر اینترنت، حتماً از حالت دامنه و TLS 1.3 (`COOKIE_SECURE=true`) استفاده نمایید.

---

# 📚 مستندات

| سند | توضیح |
|-----|-------|
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | معماری سیستم، ساختار TimescaleDB و پایپ‌لاین گزارش قطعی |
| [`docs/SECURITY.md`](./docs/SECURITY.md) | کنترل‌های امنیتی Security-by-Design و تضمین Zero-Log |
| [`docs/AGENT_DEPLOYMENT.md`](./docs/AGENT_DEPLOYMENT.md) | راهنمای کامل استقرار ایجنت روی سرورهای لینوکس و PasarGuard |
| [`docs/AI-Network-Guardian-Guide-FA.pdf`](./docs/AI-Network-Guardian-Guide-FA.pdf) | مستند جامع معماری، امنیت و راهنمای کارکرد سامانه (نسخه PDF فارسی) |
| [`GEMINI.md`](./GEMINI.md) | منشور مهندسی پروژه |
| [`README.md`](./README.md) | مستندات انگلیسی (English README) |

---

<p align="center">
  ساخته‌شده با ❤️ برای پایش امن و حافظ حریم خصوصی زیرساخت‌ها
</p>

</div>
