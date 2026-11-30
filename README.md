# AI Smart Classroom Analytics

AI Smart Classroom Analytics is a web application for reviewing student attendance and marks, identifying learners who may need support, and exporting individual student reports. It has a React and TypeScript frontend, a Flask API, and PostgreSQL for the Docker setup (SQLite for local development).

## What you can do

- View a dashboard with student counts, average attendance, average marks, and the number of learners currently marked high or critical risk.
- Browse and search the student directory. Students and parents see only their own record or linked children; faculty and administrators can see the directory.
- Review attendance and assessment records. Faculty and administrators can add attendance and marks from the dashboard.
- Run an academic-risk prediction for a student and view suggested next steps.
- Download a student summary as PDF, CSV, or XLSX.
- View account details and check notifications.

Risk is shown as **Unknown** until a prediction has been generated for that student. Predictions use the saved classifier when available and a built-in heuristic otherwise; they are decision-support estimates, not a guarantee of academic outcomes. The performance chart shows current student averages, not a historical time series.

## Run with Docker

You need Docker Desktop (or Docker Engine) with the Compose plugin. From the project root, run:

```bash
docker compose up --build
```

When the containers are ready, open **http://localhost**. The web app is served through Nginx, which routes `/api` requests to Flask. On the first startup, the API creates the demo accounts in PostgreSQL. The seed command is safe to run again; it leaves a database that already has users unchanged.

To stop the containers, press `Ctrl+C`. To stop and remove the containers while keeping the database volume, run `docker compose down`. To also delete the local Docker database and report volumes, run `docker compose down -v` (this permanently removes that Docker data).

## Demo accounts

The password for all seeded demo accounts is `ChangeMe123!`.

| Role | Email |
| --- | --- |
| Administrator | `admin@smartclassroom.local` |
| Faculty | `faculty@smartclassroom.local` |
| Student | `student1@smartclassroom.local` through `student4@smartclassroom.local` |

The seed data does not create a parent account. Parent access requires a parent user to be linked to a student in the database.

## Run locally for development

Use Python 3.12 or newer and Node.js 22 or newer. Run the API and frontend in separate terminals.

### 1. Start the API

In PowerShell, from the project root:

```powershell
Copy-Item .env.example .env
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Set-Location backend
python -m flask --app app seed
python -m flask --app app run
```

The API starts at `http://127.0.0.1:5000`. The seed step creates the demo accounts in the local SQLite database on first run. If PowerShell blocks virtual-environment activation, run `..\.venv\Scripts\python.exe -m flask --app app seed` and `..\.venv\Scripts\python.exe -m flask --app app run` from the `backend` directory.

### 2. Start the frontend

In a second terminal, from the project root:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the local URL printed by Vite, usually **http://localhost:5173**. During development, Vite proxies `/api` requests to the Flask server on port 5000.

On macOS or Linux, create and activate the virtual environment with `python3 -m venv .venv` and `source .venv/bin/activate`; the remaining package and Flask commands are the same.

## Registration and email

Registration requires a name, email, password of at least 10 characters, and one of the supported roles: `student`, `faculty`, `admin`, or `parent`. New accounts require OTP verification. To deliver verification email outside tests, configure the Flask mail settings in `.env` before starting the API. The demo accounts created by the seed command are already verified.

## API overview

All API routes are prefixed with `/api`. Authenticated endpoints require a bearer token in the `Authorization` header. See [backend/README.md](backend/README.md) for the route list and request details.

Useful endpoints include:

- `GET /api/health` - health check.
- `POST /api/auth/login` - sign in and receive an access token.
- `GET /api/dashboard` - role-filtered dashboard data and summary metrics.
- `GET /api/students` - searchable student directory for faculty and administrators.
- `GET /api/records` - attendance and assessment records visible to the signed-in user.
- `POST /api/attendance` and `POST /api/marks` - record class attendance and assessment marks (faculty and administrators).
- `POST /api/predictions` - generate and save a student risk prediction.
- `GET /api/reports/pdf`, `/api/reports/csv`, or `/api/reports/xlsx` - download a report; pass `student_id` for staff accounts.

## Project layout

- `frontend/` — React, TypeScript, and Vite web application.
- `backend/app.py` — Flask API, database models, authentication, and role checks.
- `backend/ml/` — academic-risk prediction code and model training utility.
- `backend/reports/` — PDF, CSV, and Excel report generation.
- `docker-compose.yml` and `nginx/` — local multi-container setup and web/API routing.

## Configuration and data

Docker Compose uses a PostgreSQL volume for the database and a separate volume for generated reports. Local development uses SQLite under `backend/instance/`. Set strong, unique `SECRET_KEY` and `JWT_SECRET_KEY` values in `.env` before exposing a deployment beyond a local development machine; the example values and seeded demo credentials are for development only.
