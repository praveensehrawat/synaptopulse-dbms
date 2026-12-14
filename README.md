# ⚡ SynaptoPulse — Adaptive Dual-Engine DBMS Learning Platform

[![SynaptoPulse CI](https://github.com/praveensehrawat/synaptopulse-dbms/actions/workflows/ci.yml/badge.svg)](https://github.com/praveensehrawat/synaptopulse-dbms/actions/workflows/ci.yml)

A full-stack, database-driven Learning Management System (LMS) built with **Python (Flask)**, **MySQL** (with automatic zero-latency **SQLite** fallback), and a glassmorphism **HTML/CSS/JS** frontend featuring intelligent diagnostics, gamified mastery tracking, and an interactive study companion.

---

## ✨ Key Architectural Highlights

- **Dual-Engine Relational Persistence (`db.py`)**: Uses a 20-table relational schema across `MySQL` (`schema.sql`, `seed.sql`) and `SQLite`, with cached connectivity detection and automatic SQL placeholder translation (`%s` → `?`). When MySQL is offline, queries fall back to embedded SQLite automatically.
- **Role-Based Portals (`app.py`)**: Separate authenticated workflows for **Students**, **Instructors**, and **Administrators** backed by salted password hashing (`werkzeug.security`).
- **5-Dimension Learner-Centered Modules**:
  - **My Learning DNA** (`/student/learning_dna`) & **Weak Topic Detector**: Computes a personalized Learning DNA score from quiz averages, streaks, and badges while flagging low-scoring topics.
  - **Learning Compass** (`/student/compass`): Maps topics into *Master*, *Revise*, *Explore*, and *Practice* directions with Three Futures pathways and study modes.
  - **CSE Skill Universe Map** (`/student/skill_map`): Interactive topic tracker across `DBMS`, `DSA`, `Web Dev`, `OS`, `CN`, and `OOP`.
  - **Failure-to-Recovery Lab** (`/student/recovery`): 4-step structured remediation (*Understand → Practice → Reattempt → Prove Mastery*) awarding `+50 XP` and garden flowers.
  - **Learning Mirror & Living Garden** (`/student/mirror`): Computes learner archetypes and grows virtual seeds, leaves, flowers, trees, and fruits when submitting peer explanations (`+40 XP`).
- **Pulse Companion & Daily Challenge**: Interactive AI study buddy (`/api/chatbot`) with 4 personality modes (*Mentor*, *Celebration*, *Focus*, *Friend*) plus a Daily DBMS Brain-Teaser (`/api/daily_challenge`).
- **Study Groups & Course Management**: Course-linked study circles, instructor course/material/quiz authoring, and admin moderation/report resolution.

---

## 🚀 Quick Start (Local Setup)

### 1. Clone & Install
```bash
git clone https://github.com/praveensehrawat/synaptopulse-dbms.git
cd synaptopulse-dbms
python -m venv .venv
```

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Initialize Database & Run
```bash
python init_db.py
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

*(On Windows, you can also double-click `run.bat` or `run_app.bat`.)*

---

## ⚙️ Optional MySQL & Deployment Configuration

Copy `.env.example` to `.env` (or export environment variables):
- `SECRET_KEY`: Flask session secret key
- `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`, `MYSQL_PORT`: Optional MySQL connection settings (if unavailable, SynaptoPulse runs seamlessly on SQLite)

For cloud PaaS platforms (Render / Railway / Heroku), a `Procfile` is included:
```text
web: gunicorn app:app --bind 0.0.0.0:$PORT
```

---

## 🔑 Demo Account Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| **Student** | `alex@student.com` | `password123` |
| **Instructor** | `alan@synaptopulse.com` | `password123` |
| **Admin** | `admin@synaptopulse.com` | `admin123` |

---

## 🧪 Automated Verification Suite

Run all automated unit, integration, and end-to-end tests:
```bash
python -m unittest test_app.py test_homepage_and_ai.py test_all_portions.py test_new_student.py test_e2e.py
```
- `test_app.py`: Core landing, auth, and portal routing
- `test_homepage_and_ai.py`: Personalized homepage, Daily Challenge API, Pulse companion personalities
- `test_all_portions.py`: All student, instructor, admin routes, role restrictions, and 404/error handling
- `test_new_student.py`: Full lifecycle for a newly registered student
- `test_e2e.py`: End-to-end instructor authoring, student enrollment, quiz scoring, and diagnostics

---

## 📁 Project Structure

```text
├── .github/workflows/ci.yml   # GitHub Actions CI test pipeline
├── static/                    # CSS, JS (Pulse chatbot, quiz engine, UI interactions)
├── templates/                 # Jinja2 templates (dashboards, 5-D hubs, 404/500 pages)
├── app.py                     # Flask application, routes, RBAC, heuristics
├── db.py                      # Dual-engine MySQL/SQLite controller & seed initializer
├── config.py                  # Environment & storage configuration
├── init_db.py                 # Database initialization CLI entry point
├── schema.sql                 # Full 20-table MySQL DDL schema
├── seed.sql                   # Initial MySQL demo dataset
├── requirements.txt           # Python dependencies
├── Procfile                   # Production WSGI start command
└── test_*.py                  # Automated verification suites
```
