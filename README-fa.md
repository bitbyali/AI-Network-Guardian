<p align="center">
  <a href="https://github.com/bitbyali/ai-network-guardian" target="_blank" rel="noopener noreferrer">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./docs/screenshots/logo-dark.svg">
      <img width="160" height="160" src="./docs/screenshots/logo-light.svg" alt="لوگوی AI Network Guardian">
    </picture>
  </a>
</p>

<h1 align="center">🛡️ AI Network Guardian</h1>

<p align="center" dir="rtl">
    <strong>سامانه پایش هوشمند، بدون لاگ (Zero-Log) و تشخیص ناهنجاری زیرساخت‌های PasarGuard، VPN و لینوکس</strong>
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
    <a href="https://github.com/bitbyali/ai-network-guardian/blob/main/LICENSE" target="_blank">
        <img src="https://img.shields.io/github/license/bitbyali/ai-network-guardian?style=flat-square" alt="License" />
    </a>
    <a href="https://github.com/bitbyali/ai-network-guardian" target="_blank">
        <img src="https://img.shields.io/github/stars/bitbyali/ai-network-guardian?style=social" alt="GitHub Stars" />
    </a>
</p>

<p align="center">
  <a href="./README.md">
  🇺🇸 English
  </a>
   /
  <a href="./README-fa.md">
  🇮🇷 فارسی
  </a>
</p>

<p align="center">
  <a href="https://github.com/bitbyali/ai-network-guardian" target="_blank" rel="noopener noreferrer">
    <img src="./docs/screenshots/dashboard-preview.svg" alt="پیش‌نمایش داشبورد AI Network Guardian" width="600" height="auto">
  </a>
</p>

<div dir="rtl" align="right">

## 📋 فهرست مطالب

- [📖 بررسی اجمالی](#-بررسی-اجمالی)
- [🤔 چرا از AI Network Guardian استفاده کنیم؟](#-چرا-از-ai-network-guardian-استفاده-کنیم)
  - [✨ ویژگی‌ها](#-ویژگی‌ها)
  - [✅ فازهای تکمیل‌شده](#-فازهای-تکمیلشده)
  - [🚧 در حال توسعه / جایگشت‌ها](#-در-حالتوسعه--جایگشت‌ها)
- [🧱 استک تکنولوژیک](#-استک-تکنولوژیک)
- [📂 ساختار پروژه](#-ساختار-پروژه)
- [🔌 مسیرهای API](#-مسیرهای-api)
- [🖥️ صفحات فرانت‌اند](#-صفحات-فرانت‌اند)
- [🚀 راهنمای نصب](#-راهنمای-نصب)
- [🔐 نکات امنیتی](#-نکات-امنیتی)
- [📚 مستندات](#-مستندات)

---

# 📖 بررسی اجمالی

> **AI Network Guardian چیست؟**

**AI Network Guardian** (نگهبان هوشمند شبکه) یک پلتفرم سطح پروداکشن برای پایش سلامت، تحلیل کیفیت شبکه و تشخیص هوشمند ناهنجاری است که به‌طور ویژه برای نودهای **PasarGuard**، **Xray**، **WireGuard**، **OpenVPN** و سرورهای **لینوکس** طراحی شده است. این سامانه با ترکیب **FastAPI**، **TimescaleDB**، **Redis**، **Scikit-learn** و **React 18**، جریان زنده تله‌متری، یادگیری ماشین توضیح‌پذیر، پیش‌بینی اشباع ظرفیت و دستیار امنیتی دوزبانه ناشناس‌سازی‌شده را با رعایت کامل حریم خصوصی **Zero-Log** فراهم می‌کند.

---

## 🤔 چرا از AI Network Guardian استفاده کنیم؟

ابزارهای مانیتورینگ عمومی اغلب نیازمند دسترسی `root` یا شنود بسته‌های شبکه هستند و با جمع‌آوری متادیتای حساس، حریم خصوصی کاربران VPN را به خطر می‌اندازند. **AI Network Guardian** بدون دسترسی `root` و صرفاً از طریق شمارنده‌های سطح سیستم‌عامل، وضعیت تجمیعی شبکه را پایش می‌کند، اصالت هر بسته تله‌متری را با امضای ضدتکرار `HMAC-SHA256` می‌سنجد، سهم دقیق هر شاخص در بروز ناهنجاری را توضیح می‌دهد و دارای رابط کاربری بومی **فارسی (`RTL` با تقویم جلالی)** و **انگلیسی (`LTR`)** است.

### ✨ ویژگی‌ها

**🛡️ امنیت ذاتی و حریم خصوصی کامل (Strict Zero-Log)**

- **تضمین کامل Zero-Log:** هیچ‌گونه آدرس IP کاربران VPN، درخواست‌های DNS، متادیتای ترافیک، گذرواژه یا محتوای بسته‌ها هرگز جمع‌آوری، لاگ یا ذخیره نمی‌شود؛ وضعیت اتصال‌ها صرفاً به‌صورت شمارش تجمیعی سوکت‌ها (`ESTABLISHED`، `SYN_RECV`، `TIME_WAIT`، `CLOSE_WAIT`) ثبت می‌گردد
- **ایجنت کم‌دسترسی (`بدون root`، `بدون Scapy`، `بدون CAP_NET_RAW`):** اجرا تحت کاربر اختصاصی `ainguard-agent` با محدودیت‌های سخت‌گیرانه `systemd` (`NoNewPrivileges=true` و `ProtectSystem=strict`)
- **احراز هویت ایجنت و مقابله با مسموم‌سازی داده:** رمزنگاری کلید مشتق‌شده هر ایجنت با `AES-256-GCM` در دیتابیس و اعتبارسنجی هر درخواست با امضای `HMAC-SHA256`، پنجره زمانی `±60s` و کش ضدتکرار `Nonce` در Redis
- **نشست‌های امن اپراتور و لاگ ممیزی تغییرناپذیر:** هش گذرواژه با `Argon2id`، کوکی‌های `HttpOnly` و `SameSite=Strict`، محافظ `X-CSRF-Token`، کنترل دسترسی نقش‌محور (`admin`، `operator`، `viewer`) و جدول `audit_logs` محافظت‌شده با تریگر PostgreSQL

**🧠 یادگیری ماشین توضیح‌پذیر و پیش‌بینی ظرفیت**

- **موتور تشخیص ناهنجاری دومرحله‌ای:** تشخیص آماری **Cold-Start Rolling MAD** در شروع کار و انتقال خودکار به مدل اختصاصی **Isolation Forest** به ازای هر سرور
- **بارگذاری ایمن مدل‌های ML:** ذخیره‌سازی مدل‌ها با `skops.io` و بررسی چک‌سام `SHA-256` و لیست مجاز تایپ‌ها در حافظه پیش از اجرا
- **توضیح‌پذیری شاخص‌ها (Feature Attribution):** محاسبه وزن اثرگذاری و `Z-score` هر شاخص و تولید کدهای علت استاندارد (`CPU_SPIKE`، `SYN_RECV_SURGE`، `PACKET_LOSS_SPIKE`، `MEMORY_PRESSURE`، `LATENCY_DEGRADATION`)
- **پیش‌بینی اشباع منابع:** تحلیل روند `EWMA + OLS` برای تخمین ساعات باقی‌مانده تا سقف ۹۰٪ مصرف پردازنده، حافظه، دیسک و پهنای باند

**🤖 دستیار تحلیلگر هوشمند و ناشناس‌ساز (OPSEC)**

- **لایه ناشناس‌سازی دولایه:** جایگزینی خودکار IPها و نام‌های واقعی سرور با شناسه‌های مستعار (مانند `node-eu-01`) پیش از ارسال داده به API خارجی `google-genai`
- **موتور تحلیلگر آفلاین داخلی:** ارائه تحلیل ساختاریافته فارسی و انگلیسی به‌صورت خودکار حتی در صورت عدم تنظیم `GEMINI_API_KEY`

**🌐 داشبورد زنده دوزبانه و زیرساخت ایزوله**

- **جریان زنده SSE:** دریافت آنی تله‌متری و هشدارهای تجمیع‌شده از طریق Redis Pub/Sub و Nginx بدون بافر
- **تجربه کاربری بومی دوزبانه:** پشتیبانی کامل از **فارسی (`RTL`، فونت وزیرمتن و تاریخ شمسی)** و **انگلیسی (`LTR`)** با نمودارهای بهینه‌سازی‌شده Recharts
- **معماری کانتینری ایزوله:** اجرای غیر `root` تمامی سرویس‌ها در شبکه‌های داخلی Docker (عدم انتشار پورت‌های `timescaledb` و `redis` روی هاست) پشت پراکسی معکوس امن Nginx (`access_log off`، هدرهای CSP و HSTS)

### ✅ فازهای تکمیل‌شده

- **فازهای ۰ تا ۲ (هسته امنیتی، دیتابیس و ایجنت):** پیاده‌سازی TimescaleDB و سیاست‌های فشرده‌سازی/نگهداری داده، احراز هویت `Argon2id` + کوکی امن + `CSRF` + `RBAC`، ثبت وقایع تغییرناپذیر، پایپ‌لاین دریافت تله‌متری `HMAC-SHA256` و ایجنت مستقل `ainguard-agent` با بافر حافظه در زمان قطعی شبکه
- **فاز ۳ (داشبورد دوزبانه و جریان زنده):** رابط کاربری Dark-Luxury با React 18 و TypeScript، سوئیچ آنی فارسی/انگلیسی (`RTL`/`LTR`)، تاریخ جلالی و استریم زنده `SSE`
- **فاز ۴ (موتور ML توضیح‌پذیر و مدیریت هشدار):** Cold-Start MAD و Isolation Forest اختصاصی هر نود، رجیستری امن `skops` با تایید `SHA-256` و سیستم جلوگیری از طوفان هشدار *(توجه شفاف: بنچمارک اولیه دقت و فراخوانی در `ml/evaluation/benchmark.py` روی داده‌های خطای شبیه‌سازی‌شده ارزیابی شده و کالیبراسیون روی ترافیک زنده عملیاتی در نقشه راه قرار دارد)*
- **فازهای ۵ و ۶ (پیش‌بینی ظرفیت، دستیار هوشمند و سخت‌سازی لبه شبکه):** پیش‌بینی روند اشباع منابع، دستیار تحلیلگر ناشناس‌سازی‌شده، خروجی امن گزارش‌های CSV/JSON، پیکربندی Nginx برای محیط توسعه و پروداکشن (`TLS 1.3`) و ایزولاسیون کامل Docker Compose

### 🚧 در حال توسعه / جایگشت‌ها

- **ماژول فاز ۲** (`frontend/src/pages/Phase2ModulePlaceholder.tsx`): صفحه جایگشت؛ ویژگی‌ها هنوز پیاده‌سازی نشده‌اند
- **سرویس کارکر ML:** پایپ‌لاین نمرeding ML (`backend/app/worker/`) در سیستم لوکال وجود دارد اما **حتی در `docker-compose.yml` متصل نشده است**; برای اعتبارسنجی مصنوعی می‌توانید `ml/evaluation/benchmark.py` را به صورت محلی اجرا کنید
- **تdelším کنیدن گواهی TLS/ACME:** فقط تنظیم دستی گواهی در `deploy/nginx/nginx.prod.conf`
- **ثبت خودکار نود و بروزرسانی OTA ایجنت:** برنامه‌ریزی شده، پیاده‌سازی نشده
- **کانال‌های اعلان خارجی** (ربات تلگرام، وبهوک امضا شده): برنامه‌ریزی شده، پیاده‌سازی نشده
- **ابزار بکاپ و بازیابی TimescaleDB:** برنامه‌ریزی شده، پیاده‌سازی نشده

---

# 🧱 استک تکنولوژیک

| لایه | تکنولوژی |
|------|----------|
| فرانت‌اند | React 18+, TypeScript, Vite, Tailwind CSS, `i18next` + `react-i18next`, Recharts, Framer Motion, TanStack Query |
| بک‌اند | Python 3.11+, FastAPI (async), Pydantic v2, SQLAlchemy 2.0 (async با `asyncpg`), Alembic (هجرت‌ها) |
| دیتابیس | PostgreSQL 16 + افزونه TimescaleDB (هیپرتیبل‌ها، فشرده‌سازی، سیاست نگهداری) |
| صف / کاربردی / زنده‌سازی | Redis 7 (محدودیت نرخ، کش ضدتکرار Nonce، صف کارگران غیرهمزمان، Pub/Sub برای SSE) |
| یادگیری ماشین | Scikit-learn (Isolation Forest), Pandas, NumPy, SciPy, `skops` / تایید `joblib` با چک‌سام |
| دستیار تحلیل هوشمند | 어댑تر LLM مستقل از ارائه‌دهنده پشتیبانی از **API گواهی گوگل** (`google-genai`) با موتور fallback دوزبانه قاعده-مبنای |
| ایجنت پایش | پکیج پایتون سبک (`psutil`, `httpx`, `dnspython`) |
| زیرساخت | Docker, Docker Compose, Nginx (تخمین TLS، هدرهای امنیتی، پراکسی معکوس، پشتیبانی SSE) |

---

# 📂 ساختار پروژه

```text
ai-network-guardian/
├── GEMINI.md                   # آئین مهندسی و invariantهای امنیتی
├── README.md                   # این فایل (انگلیسی)
├── README-fa.md                # مستندات فارسی
├── .env.example                # قالب پیکربندی محیط (کپی به .env)
├── .gitignore                  # قوانین نادیده گرفتن گیت
├── docker-compose.yml          # پشته (Nginx، بک‌اند، فرانت‌اند، TimescaleDB، Redis)
├── docker-compose.dev.yml      # غیرفعال‌سازی توسعه محلی
├── docker-compose.prod.yml     # غیرفعال‌سازی TLS پروداکشن
├── backend/
│   ├── app/
│   │   ├── api/v1/             # health, auth, servers, ingest, metrics, reporting, sse
│   │   ├── core/               # config, security (Argon2, JWT, HMAC), rate-limit, audit, anonymizer
│   │   ├── db/                 # محرك async, تنظیم TimescaleDB, هجرت‌های Alembic
│   │   ├── models/             # مدل‌های ORM SQLAlchemy (metric, reporting)
│   │   ├── schemas/            # esquemاها Pydantic v2 (metric, reporting)
│   │   ├── services/           # منطق پیش‌فرض سرویس‌ها
│   │   ├── worker/             # کارگر نمرeding ML (موجود لوکال؛ هنوز در docker-compose نیست)
│   │   ├── cli.py              # Seed Admin + هجرت‌ها
│   │   ├── main.py             # کارخانه برنامه FastAPI (CSRF، هدرهای امنیتی)
│   │   └── Dockerfile
│   ├── pyproject.toml
│   └── tests/
├── ml/
│   ├── pipelines/              # features, cold_start (MAD), isolation_forest, registry
│   ├── explainability/         # انتشار ویژگی + کدهای علت
│   ├── evaluation/             # benchmark.py (تشخیص خطای شبیه‌سازی)
│   ├── artifacts/              # آثار مدل نسخه‌بندی شده + مانیتورهای SHA-256 (gitignored)
│   └── datasets/               # دایرکتوری‌های داده مصنوعی / واقعی
├── agent/
│   ├── ainguard_agent/         # collectors, transport (HMAC), signer, buffer, agent_loop, simulator
│   ├── systemd/                # قالب سرویس سخت‌شده ainguard-agent.service
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── i18n/               # en.json, fa.json, config, فرمت 글سی جلالی/gregorian
│   │   ├── components/         # primitiveهای UI لکسری تاریک + Վರೆ תרשויות نمودار امن RTL
│   │   ├── pages/              # Login, Overview, Servers, ServerDetails, Reports, Settings, جایگشت فاز ۲
│   │   ├── hooks/              # هوک Stream SSE, هوک Auth، پرس‌وجوهای API
│   │   └── lib/                # مشتری API، مدیر جهت/فونت
│   ├── Dockerfile
│   └── package.json
├── deploy/
│   └── nginx/                  # پیکربندی پراکسی معکوس سخت‌شده (توسعه + TLS 1.3 پروداکشن)
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SECURITY.md
│   ├── ML_PIPELINE.md
│   └── AGENT_DEPLOYMENT.md
└── scripts/
    ├── install-panel.sh        # اسکریپت نصب تک‌دستوری پنل (تعاملی)
    └── install-node.sh         # اسکریپت نصب تک‌دستوری نود ایجنت (تعاملی)
```

---

# 🔌 مسیرهای API

تمام مسیرها با پیشوند `/api/v1` هستند:

| مسیر | توضیح | اعتبار سنجی |
|------|------|---------|
| `GET /health` | بررسی سلامت | عمومی |
| `POST /auth/login` | ورود اپراتور (مبتنی بر کوکی) | عمومی |
| `POST /auth/refresh` | 재فresh توکن دسترسی | کوکی |
| `GET /servers` | لیست سرورهای پایش شده | RBAC |
| `POST /ingest/metrics` | دریافت تله‌متری ایجنت (امضا شده HMAC) | HMAC ایجنت |
| `GET /metrics` | پرس‌وجو تاریخی معیارها | RBAC |
| `GET /reporting` | صادراتamboo CSV/JSON لاگ‌ها | RBAC |
| `GET /sse` | جریان Server-Sent Events | کوکی |

> **نوت CSRF:** درخواست‌های تغییر状態ی که کوکی نشست ندارند، نیاز به هدر معتبر `X-CSRF-Token` دارند. نقطه-getiring ایجنت (`/api/v1/ingest/metrics`) از CSRF معاف است و به تنهایی از طریق HMAC احراز هویت می‌شود.

---

# 🖥️ صفحات فرانت‌اند

| صفحه | مسیر | وضعیت |
|------|------|--------|
| ورود | `LoginPage.tsx` | ✅ پیاده‌سازی شده |
| نمای کلی / داشبورد | `OverviewPage.tsx` | ✅ پیاده‌سازی شده |
| سرورها (لیست ناوگان) | `ServersPage.tsx` | ✅ پیاده‌سازی شده |
| جزئیات سرور | `ServerDetailsPage.tsx` | ✅ پیاده‌سازی شده |
| گزارش‌ها | `ReportsPage.tsx` | ✅ پیاده‌سازی شده |
| تنظیمات | `SettingsPage.tsx` | ✅ پیاده‌سازی شده |
| ماژول فاز ۲ | `Phase2ModulePlaceholder.tsx` | 🚧 جایگشت |

پشتیبانی دوزبانه: **انگلیسی (`LTR`)** و **فارسی (`RTL`، تقویم جلالی شمسی)** از طریق `i18next`.

---

# 🚀 راهنمای نصب

## روش اول — اسکریپت نصب تک‌دستوری پنل (لینوکس / macOS — پیشنهادی)

اجرا مستقیم روی سرور تازه (در صورت عدم داشتن مخزن، به طور خودکار آن را کلون می‌کند):

```bash
curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install.sh -o install.sh && bash install.sh
```

یا اجرا از داخل مخزن کلون‌شده:

```bash
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
bash scripts/install.sh
```

اسکریپت [`scripts/install-panel.sh`](./scripts/install-panel.sh) موارد زیر را خوداتẹکسان می‌کند:

- تایید ثبت و فعال بودن `docker` و افزونه `docker compose` (نسخه v2 به بالا) قبل از ایجاد تغییر
- دریافت تعاملی نام کاربری مدیر (`ADMIN_USERNAME`) و گذرواژه پنهان (`ADMIN_PASSWORD`) به همراه تایید مجدد گذرواژه
- ساخت `.env` از روی `.env.example` (در صورت عدم وجود)، اعمال مجوز امنیتی محدود `chmod 600`، ذخیره ایمن کاراکترهای خاص، و تولید کلیدهای تصادفی ۲۵۶ بیتی (`POSTGRES_PASSWORD`، `REDIS_PASSWORD`، `JWT_SECRET_KEY`، `AGENT_KEY_PEPPER`) فقط در صورت خالی بودن یا遗留 بودن در مقدار پیش‌فرض
- ساخت و اجرای کامل پشته ایزوله با `docker compose up -d --build`
- ذخیره `ADMIN_USERNAME` و `ADMIN_PASSWORD` مستقیماً در `.env` تا هر زمان خواستید در همان فایل ویرایش کرده و با `docker compose up -d` اعمال کنید

## روش دوم — نصب دستی (لینوکس / macOS / ویندوز)

**لینوکس / macOS:**

```bash
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
cp .env.example .env
chmod 600 .env
```

**ویندوز (PowerShell):**

```powershell
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
Copy-Item .env.example .env
```

> **نکته امنیتی مهم:** قبل از اجرای سرویس‌ها، فایل `.env` را ویرایش کنید و مقادیر نمونه (`POSTGRES_PASSWORD`، `REDIS_PASSWORD`، `JWT_SECRET_KEY`، `AGENT_KEY_PEPPER`، `ADMIN_USERNAME` و `ADMIN_PASSWORD`) را با مقادیر امن جایگزین کنید:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

**اجرای کامل پشته ایزوله با Docker Compose:**

```bash
docker compose up -d --build
docker compose ps
```

### 📋 پس از نصب:

**📋 مشاهده لاگ سرویس‌ها** (برای خروج `Ctrl+C` را بزنید)

```bash
docker compose logs -f
```

**⚙️ فایل پیکربندی و اطلاعات ورود مدیر:** `./.env` (با دسترسی `chmod 600` ساخته‌شده از `./.env.example`)

- مقادیر `ADMIN_USERNAME` و `ADMIN_PASSWORD` مستقیماً داخل فایل `./.env` نگهداری می‌شوند؛ برای تغییر نام کاربری یا گذرواژه در آینده کافی است آن‌ها را داخل `./.env` ویرایش کنید (مقدار `ADMIN_PASSWORD` را داخل تک‌کوتیشن `'...'` نگه دارید) و دستور `docker compose up -d` را اجرا کنید

**🌐 آدرس دسترسی محلی به پنل:** `http://127.0.0.1:8080`

- تنها کانتینر کم‌دسترسی `nginx` روی اینترفیس لوپ‌بک هاست (`127.0.0.1:8080`) باز می‌شود و سرویس‌های `timescaledb`، `redis`، `backend` و `frontend` کاملاً در شبکه‌های داخلی Docker ایزوله هستند
- برای ورود به داشبورد از `ADMIN_USERNAME` و `ADMIN_PASSWORD` ثبت‌شده در `.env` استفاده کنید (توسط کانتینر اولیه `migrate` به صورت خودکار ایجاد و همگام‌سازی می‌شود)

**🔒 استقرار پروداکشن TLS 1.3 (`docker-compose.prod.yml` + `deploy/nginx/nginx.prod.conf`):**

- فایل‌های گواهی (`fullchain.pem` با دسترسی `0644` و `privkey.pem` با دسترسی `0600` و مالکیت `101:101`) را در مسیر `/etc/ainguard/certs` قرار دهید
- در فایل `.env` مقادیر `APP_ENV=production`، `COOKIE_SECURE=true` و `CORS_ORIGINS=["https://YOUR_DOMAIN"]` را تنظیم کنید
- استک پروداکشن را با غیرفعال‌سازی اجرا کنید:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

**🛠️ حالت توسعه محلی (`docker-compose.dev.yml`):**

- برای اجرای تست‌های `pytest`، سرور محلی `uvicorn` یا بنچمارک ML روی سیستم میزبان در کنار دیتابیس و Redis کانتینری (محدود به `127.0.0.1:5432` و `127.0.0.1:6379`):

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d timescaledb redis
```

**🔗 برای تست روی سرور راه‌دور بدون دامنه:** از تونل SSH استفاده کنید:

```bash
ssh -L 8080:127.0.0.1:8080 user@serverip
```

سپس در مرورگر خود وارد شوید: `http://127.0.0.1:8080`

> ⚠️ **صرفاً جهت تست** - برای محیط عملیاتی و اتصال ایجنت‌های راه‌دور، حتماً گواهی HTTPS را از طریق `deploy/nginx/nginx.prod.conf` فعال کنید.

### 🔧 مراحل بعدی (نصب ایجنت پایش روی نود لینوکس / PasarGuard):

ایجنت کم‌دسترسی و بدون لاگ (`ainguard-agent`) را با اسکریپت تعاملی تک‌دستوری روی سرورهای لینوکس، PasarGuard، Xray، WireGuard یا OpenVPN مستقر کنید (راهنمای کامل و جزئیات فنی در [`docs/AGENT_DEPLOYMENT.md`](./docs/AGENT_DEPLOYMENT.md)):

**نصب تک‌دستوری ایجنت روی نود (پیشنهادی):**

```bash
sudo bash <(curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install-node.sh)
```

*(یا از داخل مخزن کلون‌شده: `sudo ./scripts/install-node.sh`)*

اسکریپت [`scripts/install-node.sh`](./scripts/install-node.sh) به طور خودکار موارد زیر را انجام می‌دهد:

- ایجاد کاربر سیستمی کم‌دسترسی `ainguard-agent` (`بدون root` در زمان اجرا، `بدون Scapy`، `بدون CAP_NET_RAW`) و نصب محیط مجازی در `/opt/ainguard-agent/venv`
- ذخیره ایمن تنظیمات و توکن با مجوز محدود `0600` در هر دو فایل `./.env` و `/etc/ainguard/agent.env` (با مالکیت `ainguard-agent`)
- نصب، فعال‌سازی و راه‌اندازی مجدد سرویس سختسازی شده `ainguard-agent.service` در صورت وجود `systemd`
- نمایش جدول خلاصه اتصال به پنل اصلی در پایان نصب

---

# 🔐 نکات امنیتی

⚠️ **قبل از استقرار مطالعه کنید:**

1. **هرگز `.env` را 커밋 نکنید.** فایل gitignored است، اما اگر در سیستم خود ایجاد کرده‌اید، به عنوان حساس مد نظر داشته و قبل از پوش، رازها را rotate کنید.
2. **اعتبارنامه پیش‌فرض را تغییر دهید.** `.env.example` با مقادیر پیش‌بینی‌پذیر برای `JWT_SECRET_KEY`، `AGENT_KEY_PEPPER`، `ADMIN_USERNAME` و `ADMIN_PASSWORD` ارسال می‌شود. installer فقط اگر آنها در مقدار پیش‌فرض باقی بمانند، راز تصادفی جایگزین می‌کند — اگر شما به صورت دستی مقدار ضعیفی تعریف کنید، آن حفظ می‌شود.
3. **کلیدهای HMAC ایجنت** در حالت استراحت با `AES-256-GCM` با استفاده از `AGENT_KEY_PEPPER` رمزنگاری می‌شوند. این飢 graduate را rotate کنید اگر دزدیده شده به نظر برسد.
4. **هیچ اجرای کد از راه دور.** ایجنت هرگز از `Scapy`، `CAP_NET_RAW` یا `shell=True` استفاده نمی‌کند. معیارها صرفاً از طریق اینترفیس‌های غیر ممتاز سیستم عامل جمع‌آوری می‌شوند (`psutil`، `/proc/net/dev`، تأخیر اتصال TCP، زمان 해결 DNS از طریق `dnspython`).
5. **هیچ PII خارجی.** ناشناس‌ساز AI IPها و نام‌های میزبان واقعی را قبل از هر تماس LLM خارجی پاک می‌کند. `GEMINI_API_KEY=` را خالی بگذارید تا از موتور fallback deterministic به صورت آفلاین استفاده کنید و همه تحلیل‌ها آفلاین بمانند.

---

# 📚 مستندات

| سند | توضیح |
|------|----------|
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | معماری سیستم و جریان داده |
| [`docs/SECURITY.md`](./docs/SECURITY.md) | اصول الأمن به طراحی و کنترل‌های Zero-Log |
| [`docs/ML_PIPELINE.md`](./docs/ML_PIPELINE.md) | پامپالین ML توضیح‌پذیر و پیش‌بینی |
| [`docs/AGENT_DEPLOYMENT.md`](./docs/AGENT_DEPLOYMENT.md) | راهنمای استقرار ایجنت لینوکس و PasarGuard |
| [`GEMINI.md`](./GEMINI.md) | آئین مهندسی / invariantهای امنیتی |
| [`README.md`](./README.md) | مستندات انگلیسی (English README) |

> **مشارکت:** ثبت گزارش باگ، بررسی‌های امنیتی و ارسال Pull Request در [GitHub](https://github.com/bitbyali/ai-network-guardian) با استقبال همراه است.

---

<p align="center">
  Made with ❤️ for resilient, privacy-preserving infrastructure
</p>

</div>