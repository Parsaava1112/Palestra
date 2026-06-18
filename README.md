# 🏆 Palestera - پلتفرم مسابقات و چالش‌های برنامه‌نویسی

<div align="center">
  <img src="https://img.shields.io/badge/React-18-61DAFB?logo=react" alt="React" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Tailwind-3-38B2AC?logo=tailwind-css" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite" alt="SQLite" />
  <img src="https://img.shields.io/badge/Monaco_Editor-✓-purple" alt="Monaco Editor" />
  <img src="https://img.shields.io/badge/Piston_API-✓-orange" alt="Piston API" />
</div>

<p align="center">
  <b>یک پلتفرم گیمیفای شده برای یادگیری و رقابت در برنامه‌نویسی</b><br/>
  <i>با ویرایشگر کد واقعی، مسابقات زنده، رتبه‌بندی جهانی و طراحی نئونی - شیشه‌ای</i>
</p>

---

## ✨ ویژگی‌ها

- 🔐 **احراز هویت کامل** (ثبت‌نام / ورود با JWT)
- 🧩 **سیستم چالش‌ها** (طبقه‌بندی شده در سطح‌های آسان، متوسط، سخت)
- ⚔️ **مسابقات زنده** (معمایی و داستانی) با امکان ارسال کد و ارزیابی خودکار
- 🤖 **اجرای کد واقعی** با استفاده از [Piston API](https://github.com/engineer-man/piston)
- 📝 **ویرایشگر کد حرفه‌ای** (Monaco Editor - همان ویرایشگر VS Code)
- 🏅 **سیستم امتیازدهی و رتبه‌بندی** (امتیاز کلی، رتبه جهانی و ایران)
- 🛡️ **پنل ادمین** برای ساخت چالش و مسابقه
- 🎨 **طراحی مدرن** با سبک **Cyberpunk + Glassmorphism + Neon**
- 📊 **داشبورد گیمیفیکیشن** با نمایش لول، استریک، ماموریت‌ها، دستاوردها، مهارت‌ها و نقشه فعالیت
- 📱 **کاملاً واکنش‌گرا** (Mobile Friendly)

---

## 🧰 تکنولوژی‌ها

| بخش       | تکنولوژی‌ها |
|-----------|-------------|
| **فرانت‌اند** | React 18, React Router v6, Tailwind CSS (CDN), Font Awesome, Monaco Editor, Axios |
| **بک‌اند** | FastAPI, SQLAlchemy, SQLite, JWT (python-jose), bcrypt |
| **اجرای کد** | Piston API (Public) |
| **دیتابیس** | SQLite (توسعه)، قابل ارتقاء به PostgreSQL |

---

## 📁 ساختار پروژه
palestera/
├── frontend/ # React App (Create React App)
│ ├── public/
│ │ └── index.html
│ ├── src/
│ │ ├── api/ # تنظیمات axios
│ │ ├── components/ # کامپوننت‌های مشترک (Layout, Loader, CodeEditor, ProtectedRoute,...)
│ │ ├── contexts/ # Context API (AuthContext)
│ │ ├── pages/ # صفحات (Home, Auth, Challenges, Competitions, Profile, Admin, 404)
│ │ ├── App.js
│ │ ├── index.js
│ │ └── index.css # استایل‌های نئونی / شیشه‌ای
│ └── package.json
├── backend/ # FastAPI
│ ├── main.py # تمام مدل‌ها، اندپوینت‌ها و منطق سرور
│ ├── database.py # تنظیمات اتصال دیتابیس
│ └── requirements.txt
└── README.md

text

---

## 🚀 راه‌اندازی سریع

### 1. پیش‌نیازها
- **Node.js** (نسخه 16 یا بالاتر)
- **Python** (3.9 یا بالاتر)
- **pip**

### 2. کلون کردن پروژه
```bash
git clone https://github.com/YOUR_USERNAME/palestera.git
cd palestera
3. اجرای بک‌اند
bash
cd backend
pip install -r requirements.txt
uvicorn main:app --port 8000 --reload
بک‌اند روی http://localhost:8000 در دسترس خواهد بود.
در اولین اجرا، دیتابیس palestera.db ساخته و داده‌های نمونه (چالش‌ها و مسابقات) اضافه می‌شود.

4. اجرای فرانت‌اند (حالت توسعه)
bash
cd frontend
npm install
npm start
فرانت‌اند روی http://localhost:3000 اجرا می‌شود.

توجه: در حالت توسعه، درخواست‌های API به بک‌اند (پورت 8000) را می‌توان با اضافه کردن "proxy": "http://localhost:8000" در package.json مدیریت کرد.

5. نسخه نهایی (Production)
bash
cd frontend
npm run build
cd ../backend
uvicorn main:app --port 8000
سپس به http://localhost:8000 مراجعه کنید.
بک‌اند فایل‌های build شده را سرو می‌کند.

🔑 اطلاعات پیش‌فرض
کاربر ادمین:

نام کاربری: admin

رمز عبور: 1391
(پس از ورود به /admin هدایت شوید)

کاربران عادی:
می‌توانید از طریق فرم ثبت‌نام حساب جدید بسازید.

📌 مسیرهای اصلی
مسیر	توضیح
/	صفحه اصلی (لندینگ)
/auth	ورود / ثبت‌نام (کارت سه‌بعدی چرخشی)
/challenges	لیست چالش‌ها
/challenges/:id	حل چالش با ویرایشگر کد
/competitions	لیست مسابقات
/competitions/:id	جزئیات مسابقه (پیش‌نمایش / فعال / پایان‌یافته)
/profile	داشبورد گیمیفیکیشن
/admin	پنل مدیریت (فقط ادمین)
*	صفحه ۴۰۴
🎮 مکانیزم‌های بازی‌وارسازی (Gamification)
سطح کاربر (Level): بر اساس امتیاز کلی تغییر می‌کند.

آواتار پویا: با افزایش سطح، آواتار شما ارتقاء می‌یابد (مبتدی → برنامه‌نویس → متخصص → قهرمان → افسانه).

استریک روزانه: تعداد روزهای متوالی فعالیت.

ماموریت‌های روزانه: چالش‌هایی برای دریافت XP اضافی.

دستاوردها: مدال‌هایی که با رسیدن به اهداف خاص باز می‌شوند.

نقشه فعالیت: مشابه GitHub، نمایانگر ۳۶۵ روز گذشته.

نمودار پیشرفت و مهارت‌ها: وضعیت تسلط بر حوزه‌های مختلف.

🤖 اجرای کد با Piston
پلتفرم از Piston API برای اجرای کد به صورت امن و ایزوله استفاده می‌کند.
زبان‌های پشتیبانی‌شده: Python, JavaScript, C++ (قابل گسترش).

در صفحهٔ چالش‌ها یا مسابقات، کد خود را بنویسید.

دکمه اجرا خروجی را نشان می‌دهد.

دکمه ارسال کد شما را با پاسخ صحیح مقایسه کرده و امتیاز می‌دهد.

🛡️ امنیت
تمام رمزهای عبور با bcrypt هش می‌شوند.

احراز هویت مبتنی بر JWT با زمان انقضای ۶۰ دقیقه.

اندپوینت‌های حساس فقط با توکن معتبر قابل دسترسی هستند.

کاربران غیرمجاز از پنل ادمین و بخش‌های خصوصی دور نگه داشته می‌شوند.

🔮 برنامه‌های آینده
اضافه کردن زبان‌های برنامه‌نویسی بیشتر (Java, Go, Rust)

سیستم تست‌های مخفی چندگانه (چندین تست کیس)

آپلود فایل کد

پروفایل عمومی و لیدربورد جهانی

چت زنده در مسابقات

موبایل اپ (PWA)

🤝 مشارکت
پیشنهادات و مشارکت‌های شما خوش‌آمد است!
لطفاً ابتدا یک Issue باز کنید و در مورد تغییرات مورد نظر بحث کنید.
برای مشارکت:

پروژه را Fork کنید.

یک Branch جدید بسازید (feature/YourFeature)

تغییرات خود را Commit کنید.

Branch را Push کنید.

یک Pull Request باز کنید.

📄 مجوز
این پروژه تحت مجوز MIT منتشر شده است.
برای اطلاعات بیشتر فایل LICENSE را مطالعه کنید.

<p align="center"> ساخته شده با ❤️ و کدهای بی‌خوابی شبانه </p> ```