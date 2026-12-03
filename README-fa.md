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

> **ناوبری سریع** - به هر بخش زیر پرش کنید

-   [📖 بررسی اجمالی](#-بررسی-اجمالی)
    -   [🤔 چرا از AI Network Guardian استفاده کنیم؟](#-چرا-از-ai-network-guardian-استفاده-کنیم)
        -   [✨ ویژگی‌ها](#-ویژگیها)
        -   [✅ فازهای تکمیل‌شده](#-فازهای-تکمیلشده)
-   [🚀 راهنمای نصب](#-راهنمای-نصب)
-   [🧭 نقشه راه](#-نقشه-راه)
-   [📚 مستندات](#-مستندات)

---

# 📖 بررسی اجمالی

> **AI Network Guardian چیست؟**

**AI Network Guardian** (نگهبان هوشمند شبکه) یک پلتفرم سطح پروداکشن برای پایش سلامت، تحلیل کیفیت شبکه و تشخیص هوشمند ناهنجاری است که به‌طور ویژه برای نودهای **PasarGuard**، **Xray**، **WireGuard**، **OpenVPN** و سرورهای **لینوکس** طراحی شده است. این سامانه با ترکیب **FastAPI**، **TimescaleDB**، **Redis**، **Scikit-learn** و **React 18**، جریان زنده تله‌متری، یادگیری ماشین توضیح‌پذیر، پیش‌بینی اشباع ظرفیت و دستیار امنیتی دوزبانه ناشناس‌سازی‌شده را با رعایت کامل حریم خصوصی **Zero-Log** فراهم می‌کند.

---

## 🤔 چرا از AI Network Guardian استفاده کنیم؟

> **حریم خصوصی Zero-Log، هوش مصنوعی توضیح‌پذیر، معماری امن**

ابزارهای مانیتورینگ عمومی اغلب نیازمند دسترسی `root` یا شنود بسته‌های شبکه هستند و با جمع‌آوری متادیتای حساس، حریم خصوصی کاربران VPN را به خطر می‌اندازند. **AI Network Guardian** بدون دسترسی `root` و صرفاً از طریق شمارنده‌های سطح سیستم‌عامل، وضعیت تجمیعی شبکه را پایش می‌کند، اصالت هر بسته تله‌متری را با امضای ضدتکرار `HMAC-SHA256` می‌سنجد، سهم دقیق هر شاخص در بروز ناهنجاری را توضیح می‌دهد و دارای رابط کاربری بومی **فارسی (`RTL` با تقویم جلالی)** و **انگلیسی (`LTR`)** است.

---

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
- **تجربه کاربری بومی دوزبانه:** پشتیبانی کامل از **فارسی (`RTL`، فونت وزیرمتن و تاریخ شمسی)** و **انگلیسی (`LTR`)** با نمودارهای بهینه‌سازی‌شده
- **معماری کانتینری ایزوله:** اجرای غیر `root` تمامی سرویس‌ها در شبکه‌های داخلی Docker (عدم انتشار پورت‌های `timescaledb` و `redis` روی هاست) پشت پراکسی معکوس امن Nginx (`access_log off`، هدرهای CSP و HSTS)

---

### ✅ فازهای تکمیل‌شده

- **فازهای ۰ تا ۲ (هسته امنیتی، دیتابیس و ایجنت):** پیاده‌سازی TimescaleDB و سیاست‌های فشرده‌سازی/نگهداری داده، احراز هویت `Argon2id` + کوکی امن + `CSRF` + `RBAC`، ثبت وقایع تغییرناپذیر، پایپ‌لاین دریافت تله‌متری `HMAC-SHA256` و ایجنت مستقل `ainguard-agent` با بافر حافظه در زمان قطعی شبکه
- **فاز ۳ (داشبورد دوزبانه و جریان زنده):** رابط کاربری Dark-Luxury با React 18 و TypeScript، سوئیچ آنی فارسی/انگلیسی (`RTL`/`LTR`)، تاریخ جلالی و استریم زنده `SSE`
- **فاز ۴ (موتور ML توضیح‌پذیر و مدیریت هشدار):** پردازشگر غیرهمزمان Redis، الگوریتم‌های Cold-Start MAD و Isolation Forest اختصاصی هر نود، رجیستری امن `skops` با تایید `SHA-256` و سیستم جلوگیری از طوفان هشدار *(توجه شفاف: بنچمارک اولیه دقت و فراخوانی در `ml/evaluation/benchmark.py` روی داده‌های خطای شبیه‌سازی‌شده ارزیابی شده و کالیبراسیون روی ترافیک زنده عملیاتی در نقشه راه قرار دارد)*
- **فازهای ۵ و ۶ (پیش‌بینی ظرفیت، دستیار هوشمند و سخت‌سازی لبه شبکه):** پیش‌بینی روند اشباع منابع، دستیار تحلیلگر ناشناس‌سازی‌شده، خروجی امن گزارش‌های CSV/JSON، پیکربندی Nginx برای محیط توسعه و پروداکشن (`TLS 1.3`) و ایزولاسیون کامل Docker Compose

---

# 🚀 راهنمای نصب

> **شروع سریع** - راه‌اندازی کامل AI Network Guardian در چند دقیقه با اسکریپت نصب تعاملی تک‌دستوری یا Docker Compose

### روش اول — اسکریپت نصب تعاملی تک‌دستوری پنل (لینوکس / macOS — پیشنهادی)

اجرای مستقیم روی سرور لینوکس (در صورت عدم وجود مخزن، به‌طور خودکار آن را دریافت می‌کند):

</div>

<div dir="ltr" align="left">

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install-panel.sh)
```

</div>

<div dir="rtl" align="right">

یا اجرا از داخل پوشه کلون‌شده مخزن:

</div>

<div dir="ltr" align="left">

```bash
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
./scripts/install-panel.sh
```

</div>

<div dir="rtl" align="right">

کارهایی که اسکریپت [`scripts/install-panel.sh`](./scripts/install-panel.sh) به‌صورت خودکار انجام می‌دهد:
- بررسی نصب و فعال بودن `docker` و افزونه `docker compose` (نسخه v2 به بالا)
- دریافت تعاملی نام کاربری مدیر (`ADMIN_USERNAME`) و گذرواژه مخفی (`ADMIN_PASSWORD`) به همراه تایید مجدد گذرواژه
- ساخت فایل `.env` از روی `.env.example` (در صورت عدم وجود)، اعمال مجوز امنیتی محدود `chmod 600`، ذخیره‌سازی ایمن کاراکترهای خاص و تولید کلیدهای تصادفی ۲۵۶ بیتی (`POSTGRES_PASSWORD`، `REDIS_PASSWORD`، `JWT_SECRET_KEY` و `AGENT_KEY_PEPPER`) صرفاً در صورت خالی بودن یا پیش‌فرض بودن (بدون بازنویسی کلیدهای قبلی)
- ساخت و اجرای کامل سرویس‌های ایزوله با دستور `docker compose up -d --build`
- ذخیره‌سازی `ADMIN_USERNAME` و `ADMIN_PASSWORD` مستقیماً داخل `.env` تا هر زمان نیاز داشتید بتوانید آن‌ها را در همان فایل ویرایش کرده و با اجرای `docker compose up -d` اعمال نمایید

---

### روش دوم — نصب دستی (لینوکس / macOS / ویندوز)

**لینوکس / macOS:**

</div>

<div dir="ltr" align="left">

```bash
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
cp .env.example .env
chmod 600 .env
```

</div>

<div dir="rtl" align="right">

**ویندوز (PowerShell):**

</div>

<div dir="ltr" align="left">

```powershell
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
Copy-Item .env.example .env
```

</div>

<div dir="rtl" align="right">

> **نکته امنیتی مهم:** پیش از اجرای سرویس‌ها، فایل `.env` را ویرایش کرده و مقادیر نمونه (`POSTGRES_PASSWORD`، `REDIS_PASSWORD`، `JWT_SECRET_KEY`، `AGENT_KEY_PEPPER`، `ADMIN_USERNAME` و `ADMIN_PASSWORD`) را با مقادیر امن جایگزین کنید:

</div>

<div dir="ltr" align="left">

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

</div>

<div dir="rtl" align="right">

**اجرای کامل پشته ایزوله با Docker Compose:**

</div>

<div dir="ltr" align="left">

```bash
docker compose up -d --build
docker compose ps
```

</div>

<div dir="rtl" align="right">

### 📋 پس از نصب:

**📋 مشاهده لاگ سرویس‌ها** (برای خروج `Ctrl+C` را بزنید)

</div>

<div dir="ltr" align="left">

```bash
docker compose logs -f
```

</div>

<div dir="rtl" align="right">

**⚙️ فایل پیکربندی و اطلاعات ورود مدیر:** `./.env` (با دسترسی `chmod 600` ساخته‌شده از `./.env.example`)
- مقادیر `ADMIN_USERNAME` و `ADMIN_PASSWORD` مستقیماً داخل فایل `./.env` نگهداری می‌شوند؛ برای تغییر نام کاربری یا گذرواژه در آینده کافی است آن‌ها را داخل `./.env` ویرایش کرده (مقدار `ADMIN_PASSWORD` را داخل تک‌کوتیشن `'...'` نگه دارید) و دستور `docker compose up -d` را اجرا کنید

**🌐 آدرس دسترسی محلی به پنل:** `http://127.0.0.1:8080`
- تنها کانتینر کم‌دسترسی `nginx` روی اینترفیس لوپ‌بک هاست (`127.0.0.1:8080`) باز می‌شود و سرویس‌های `timescaledb`، `redis`، `backend`، `worker` و `frontend` کاملاً در شبکه‌های داخلی Docker ایزوله هستند
- برای ورود به داشبورد از `ADMIN_USERNAME` و `ADMIN_PASSWORD` ثبت‌شده در `.env` استفاده کنید (توسط کانتینر اولیه `migrate` به‌صورت خودکار ایجاد و همگام‌سازی می‌شود)

**🔒 استقرار عملیاتی با گواهی امنیتی TLS 1.3 (`docker-compose.prod.yml` + `deploy/nginx/nginx.prod.conf`):**
- فایل‌های گواهی (`fullchain.pem` با سطح دسترسی `0644` و `privkey.pem` با سطح دسترسی `0600` و مالکیت `101:101`) را در مسیر `/etc/ainguard/certs` قرار دهید
- در فایل `.env` مقادیر `APP_ENV=production`، `COOKIE_SECURE=true` و `CORS_ORIGINS=["https://YOUR_DOMAIN"]` را تنظیم نمایید
- استک عملیاتی را با فایل override پروداکشن اجرا کنید (`docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`) تا پورت‌های `80:8080` و `443:8443` به همراه مسیر `/var/www/certbot` برای تمدید خودکار بدون قطعی فعال شوند

**🛠️ حالت توسعه محلی (`docker-compose.dev.yml`):**
- برای اجرای تست‌های `pytest`، سرور محلی `uvicorn` یا بنچمارک ML روی سیستم میزبان در کنار دیتابیس و Redis کانتینری (محدود به `127.0.0.1:5432` و `127.0.0.1:6379`):

</div>

<div dir="ltr" align="left">

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d timescaledb redis
```

</div>

<div dir="rtl" align="right">

**🔗 برای تست روی سرور راه‌دور بدون دامنه:** از تونل SSH استفاده کنید (دستور زیر)

---

</div>

<div dir="ltr" align="left">

```bash
ssh -L 8080:127.0.0.1:8080 user@serverip
```

</div>

<div dir="rtl" align="right">

سپس در مرورگر خود وارد شوید: `http://127.0.0.1:8080`

> ⚠️ **صرفاً جهت تست** - برای محیط عملیاتی و اتصال ایجنت‌های راه‌دور، حتماً گواهی HTTPS را از طریق `deploy/nginx/nginx.prod.conf` فعال کنید.

### 🔧 مراحل بعدی (نصب ایجنت پایش روی نود لینوکس / PasarGuard):

ایجنت کم‌دسترسی و بدون لاگ (`ainguard-agent`) را با اسکریپت تعاملی تک‌دستوری روی سرورهای لینوکس، PasarGuard، Xray، WireGuard یا OpenVPN مستقر کنید (راهنمای کامل و جزئیات فنی در [`docs/AGENT_DEPLOYMENT.md`](./docs/AGENT_DEPLOYMENT.md)):

**نصب تک‌دستوری ایجنت روی نود (پیشنهادی):**

</div>

<div dir="ltr" align="left">

```bash
sudo bash <(curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install-node.sh)
```

</div>

<div dir="rtl" align="right">

*(یا از داخل مخزن کلون‌شده: `sudo ./scripts/install-node.sh`)*

کارهایی که اسکریپت [`scripts/install-node.sh`](./scripts/install-node.sh) به‌طور خودکار انجام می‌دهد:
- ایجاد کاربر سیستمی کم‌دسترسی `ainguard-agent` (`بدون root` در زمان اجرا، `بدون Scapy`، `بدون CAP_NET_RAW`) و نصب محیط مجازی در `/opt/ainguard-agent/venv`
- ذخیره‌سازی ایمن تنظیمات و توکن با مجوز محدود `0600` در هر دو فایل `./.env` و `/etc/ainguard/agent.env` (با مالکیت `ainguard-agent`)
- نصب، فعال‌سازی و راه‌اندازی مجدد سرویس سخت‌سازی‌شده `ainguard-agent.service` در صورت وجود `systemd`
- نمایش جدول خلاصه اتصال به پنل اصلی در پایان نصب شامل: **شناسه اسلاگ (`Node Slug`)**، **شناسه یکتای نود (`Node Server ID`)**، **آدرس IP/دامنه مرجع نود**، **آدرس پنل اصلی**، **آدرس دریافت تله‌متری (`Ingest URL`: `/api/v1/ingest/metrics`)**، **توکن ایجنت (`agk_...`)**، **مسیر فایل‌های `.env`** و **وضعیت سرویس `systemd`**
- امکان ویرایش مجدد اطلاعات اتصال در آینده مستقیماً از داخل `./.env` و اعمال آن با دستور `sudo ./scripts/install-node.sh --sync-env`

<details>
<summary><strong>راهنمای نصب دستی گام‌به‌گام ایجنت (برای مشاهده کلیک کنید)</strong></summary>

</div>

<div dir="ltr" align="left">

```bash
# 1. Create dedicated unprivileged user & directories (NO root, NO CAP_NET_RAW)
sudo useradd --system --no-create-home --shell /usr/sbin/nologin ainguard-agent
sudo mkdir -p /opt/ainguard-agent /etc/ainguard

# 2. Install standalone agent package into /opt/ainguard-agent/venv
sudo python3 -m venv /opt/ainguard-agent/venv
sudo /opt/ainguard-agent/venv/bin/pip install --upgrade pip /path/to/agent

# 3. Provision strict 0600 credentials (--token CLI flag is blocked to protect /proc/cmdline)
sudo install -m 0600 -o ainguard-agent -g ainguard-agent /dev/null /etc/ainguard/agent.env
sudo nano /etc/ainguard/agent.env   # Set AINGUARD_BACKEND_URL, AINGUARD_SERVER_ID, AINGUARD_AGENT_TOKEN

# 4. Enable hardened systemd service (NoNewPrivileges=true, ProtectSystem=strict)
sudo cp /path/to/agent/systemd/ainguard-agent.service /etc/systemd/system/ainguard-agent.service
sudo systemctl daemon-reload
sudo systemctl enable --now ainguard-agent.service
```

</div>

<div dir="rtl" align="right">

</details>

---

# 🧭 نقشه راه

> **فازهای پیش‌رو** - قابلیت‌ها و خودکارسازی‌های برنامه‌ریزی‌شده برای نسخه‌های آینده

**⚡ خودکارسازی گواهی TLS و ابزار مدیریت CLI پنل**
- توسعه اسکریپت تعاملی نصب پنل ([`scripts/install-panel.sh`](./scripts/install-panel.sh)) با دریافت و تمدید خودکار گواهی‌های ACME/TLS 1.3 و افزودن دستورات خط فرمان مدیریت پنل (`status`، `update`، `rotate-secrets`)

**🛰️ ثبت خودکار نود با توکن موقت و بروزرسانی امن ایجنت**
- گسترش اسکریپت نصب نود ([`scripts/install-node.sh`](./scripts/install-node.sh)) با توکن‌های ثبت یک‌بارمصرف زمان‌دار از پنل اصلی و بروزرسانی خودکار با بررسی چک‌سام `SHA-256`

**🔗 مدیریت یکپارچه چند نود و کانال‌های اطلاع‌رسانی خارجی**
- افزودن سریع‌تر نودها از داخل داشبورد، کالیبراسیون آستانه‌های یادگیری ماشین روی ترافیک واقعی پروداکشن، ابزار پشتیبان‌گیری و بازیابی خودکار TimescaleDB و ارسال هشدارهای امنیتی به کانال‌های خارجی (ربات تلگرام و Webhook)

---

# 📚 مستندات

**📖 مستندات فنی و راهنماهای استقرار** - جزئیات کامل معماری و امنیت در مخزن پروژه:

🏗️ **[معماری سیستم و جریان داده (Architecture)](./docs/ARCHITECTURE.md)**

🛡️ **[اصول امنیت ذاتی و حریم خصوصی Zero-Log (Security)](./docs/SECURITY.md)**

🧠 **[پایپ‌لاین یادگیری ماشین توضیح‌پذیر و پیش‌بینی ظرفیت (ML Pipeline)](./docs/ML_PIPELINE.md)**

🛰️ **[راهنمای استقرار ایجنت روی سرورهای لینوکس و PasarGuard](./docs/AGENT_DEPLOYMENT.md)**

🇺🇸 **[مستندات انگلیسی (English README)](./README.md)**

> **مشارکت:** ثبت گزارش باگ، بررسی‌های امنیتی و ارسال Pull Request در [GitHub](https://github.com/bitbyali/ai-network-guardian) با استقبال همراه است.

---

</div>

<p align="center">
  Made with ❤️ for resilient, privacy-preserving infrastructure
</p>
