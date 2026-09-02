# Intelligent RPA System

A web-based Robotic Process Automation (RPA) platform built with **Python** and
**Streamlit**, designed to reduce manual, repetitive office work through a simple,
transparent dashboard.

## Current Features (MCA Mini Project scope)

- **Real Excel/CSV data-cleaning automation**
  - Upload a `.csv` or `.xlsx` file
  - Preview the raw data
  - Remove duplicate records
  - Trim unnecessary whitespace from every text column
  - Remove fully empty rows
  - Download the cleaned file in its original format
- **Persistent audit trail (SQLite)**
  - Every run is logged with status, start/end time, execution time, and a
    row-count/before-after summary
- **Live dashboard**
  - Total jobs, successful jobs, failed jobs, success rate, average execution time
  - Charts for job status breakdown and execution time trend
- **Job history page**
  - Filter by status, export history as CSV, clear history (admin)

## Project Structure

```
rpa_system/
├── app.py               # Streamlit UI: dashboard, cleaning page, history, about
├── theme.py              # Dark cinematic design system (CSS + header components)
├── database.py           # SQLite schema, job logging, user accounts, metrics
├── auth.py                # Password hashing (PBKDF2 + salt)
├── cleaning_engine.py     # Core cleaning logic (UI-independent, testable)
├── file_engine.py          # File organize/rename logic
├── email_engine.py         # SMTP send / IMAP read logic
├── .streamlit/config.toml  # Native dark theme so all widgets match the design
├── requirements.txt
└── README.md
```

## Setup

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py
```

The app will open at `http://localhost:8501`. A `rpa_system.db` SQLite file is
created automatically in the project folder on first run — no manual DB setup
needed.

## How it Works

1. **Upload** — `cleaning_engine.read_uploaded_file()` reads the file into a
   pandas DataFrame using the right engine for CSV vs Excel.
2. **Clean** — `cleaning_engine.clean_dataframe()` applies the selected
   operations (dedupe, trim, drop-empty) and returns both the cleaned
   DataFrame and a summary of what changed.
3. **Log** — `database.log_job()` writes a row to the `jobs` table capturing
   status, timestamps, execution time, and row counts — this is what powers
   the dashboard.
4. **Download** — `cleaning_engine.dataframe_to_bytes()` serializes the
   cleaned DataFrame back to CSV or XLSX bytes for the Streamlit download
   button.

## Roadmap (MCA Major Project scope)

These are natural next modules, each following the same pattern (a UI page +
an engine module + a `log_job()` call so it shows up on the dashboard
automatically):

- **Browser automation** — Selenium/Playwright-driven web tasks
- **Email automation** — send/read/parse emails (e.g. via `imaplib`/`smtplib`
  or the Gmail API)
- **File automation** — batch rename, move, organize files/folders
- **Natural-language task input** — parse a plain-English instruction into a
  structured automation job (LLM-assisted)
- **Job scheduling** — recurring jobs via `APScheduler` or a background
  worker
- **Advanced analytics** — trends over time, per-user stats, anomaly flags
- **User authentication** — login/roles (e.g. `streamlit-authenticator`)
- **AI-based workflow generation** — describe a task, get an automation
  pipeline generated automatically

## Tech Stack

Python · Streamlit · SQLite · Pandas · OpenPyXL
