# AI Smart Classroom Analytics

Role-based classroom analytics, academic-risk prediction, and reporting platform.

## Quick start

```bash
docker compose up --build
```

Open `http://localhost`. The API is served at `/api`; API documentation is in `backend/README.md`.

For local development, copy `.env.example` to `.env`, create a Python virtual environment, install `backend/requirements.txt`, run `flask --app app seed` from `backend` once to create demo accounts, then run `flask --app app run`. In another terminal run `npm install && npm run dev` in `frontend`.

Demo sign-in: `admin@smartclassroom.local` / `ChangeMe123!`.
