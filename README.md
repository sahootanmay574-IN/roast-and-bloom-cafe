# Roast & Bloom — Cafe Customer Retention & Automation System

A complete, beginner-friendly system built with **Python + SQLite + HTML/CSS/JS** (zero external libraries required).

## What's Included

1. **Customer Front Page (`/`)** — `static/index.html` & `static/app.js`
   - Mobile-friendly QR signup page for your cafe tables/counter.
   - Displays active cafe offers and gives new signups an instant `WELCOME-...10` discount code.
2. **Database (`cafe_customers.db`)** — `database.py`
   - Stores customers (`name`, `phone`, `email`, `birthday`, `favorite_drink`, `visits`, `opt_in`), offers, and message logs.
3. **Customer Sheet & Automation Hub (`/admin`)** — `static/admin.html` & `static/admin.js`
   - View, search, and filter all customers in a spreadsheet-like table.
   - Track repeat visits with a `+1` button.
   - **Download CSV Sheet** (`cafe_customers_sheet.csv`) for Excel or Google Sheets.
   - **Run Birthday Check Now** or **Broadcast Ongoing Offers** with one click.
4. **Automation Engine** — `automation.py` & `messaging.py`
   - Sends personalized welcome messages, daily birthday treats, and offer broadcasts.
   - Runs in **Sandbox Mode** by default (safely logs every message so you can test without paying for APIs).

## How to Run

```bash
cd /home/antigravity/cafe-automation
python3 server.py
```

Then open:
- **Customer Front Page:** `http://localhost:8080/`
- **Customer Sheet & Automations:** `http://localhost:8080/admin`

## How to Automate Birthdays Daily (Optional)

Run this command once a day (or schedule it with `cron` on Linux/Mac):

```bash
python3 automation.py --birthdays
```

## Going Live with Real Emails (Optional)

Set these environment variables before starting `server.py` to send real emails via SMTP (e.g., Gmail App Password or Brevo):

```bash
export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
export SMTP_USER="yourcafe@gmail.com"
export SMTP_PASS="your-app-password"
python3 server.py
```
