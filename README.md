# Auto-Flow-AI – Intelligent Business Workflow Automation Platform

<p align="center">
  <img src="frontend/public/logo.png" alt="AI AutoFlow Logo" width="320" />
</p>

A production-style, full-stack AI-powered business workflow automation platform built with **FastAPI**, **MongoDB Atlas (Motor)**, **Groq LLM**, **Celery + Redis**, and **React + Tailwind CSS + Recharts**.

---

## Key Features

- **Authentication & RBAC:** JWT authentication, bcrypt password hashing, Admin & Employee roles, profile & password management.
- **AI Email Intelligence:** Ingest emails, classify into 6 business categories, detect urgency & sentiment, summarize with Groq LLM (with deterministic fallback), assign departments, and generate human-reviewed reply drafts (never auto-sent).
- **Smart Document Processing:** Upload PDFs, extract text via PyMuPDF / pdfplumber, extract structured invoice metadata (invoice number, vendor, date, total amount, payment status) with Groq AI, and export extracted JSON.
- **Workflow Automation Engine:** Reusable Python rule engine (`WHEN` trigger → `IF` conditions → `THEN` actions: set priority, assign department, create task, notify, generate daily report) with execution logs & duration tracking.
- **Task Management:** Create, search, filter, update status inline, track auto-generated workflow tasks, and manage due dates.
- **AI Business Analytics:** Real-time MongoDB KPI metrics, 7/14/30-day activity charts, category & status breakdowns, and Groq AI executive business summaries.
- **Activity Logs & Notifications:** Live audit feed with unread badges and mark-as-read controls.

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 19, Vite, Tailwind CSS, React Router, Axios, Recharts |
| **Backend** | Python 3, FastAPI, Pydantic v2, PyJWT, bcrypt, PyMuPDF, pdfplumber |
| **AI** | Groq API (`openai/gpt-oss-20b`) + structured JSON output + deterministic fallback |
| **Database** | MongoDB Atlas (Motor async driver) |
| **Automation** | Python Rule Engine, Celery, Redis |
| **Testing** | Pytest, pytest-asyncio, httpx, mongomock-motor |

---

## Project Structure

```text
Auto-Flow-AI/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers (auth, emails, documents, workflows, tasks, analytics, activity)
│   │   ├── automation/     # RuleEvaluator, Celery background tasks & Beat scheduler
│   │   ├── models/         # Domain enums & MongoDB collection schemas
│   │   ├── schemas/        # Pydantic request/response contracts
│   │   ├── services/       # Business logic & Groq AI service
│   │   ├── utils/          # JWT/bcrypt security, PDF validation, logger, demo seeder
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/              # 12 automated Pytest integration & unit tests
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── public/logo.png
│   ├── src/
│   │   ├── components/     # Reusable UI components & AppShell/Sidebar/TopNav
│   │   ├── context/        # AuthContext
│   │   ├── pages/          # Dashboard, Emails, Documents, Workflows, Tasks, Analytics, Activity, Settings, Login, Register
│   │   ├── services/       # Axios API client with JWT & 401 interceptors
│   │   └── utils/          # Formatting helpers & badges
│   ├── .env.example
│   └── vercel.json
└── render.yaml
```

---

## Local Setup

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env with your MONGODB_URI, GROQ_API_KEY, and JWT_SECRET_KEY

uvicorn app.main:app --reload --port 8000
```

API Docs available at `http://localhost:8000/docs` and health check at `http://localhost:8000/health`.

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

### 3. Run Tests

```bash
cd backend
pytest -v
```

---

## Deployment

- **Backend (Render):** Connect this GitHub repo to Render using [`render.yaml`](render.yaml) and configure `MONGODB_URI`, `GROQ_API_KEY`, and `CORS_ORIGINS`.
- **Frontend (Vercel):** Import the `frontend/` directory in Vercel (`vercel.json` is pre-configured for SPA routing) and set `VITE_API_BASE_URL` to your deployed Render backend URL + `/api`.
- **Database:** MongoDB Atlas (whitelist Render IPs or `0.0.0.0/0`).
