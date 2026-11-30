# API

`POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/verify-otp`, `POST /api/auth/forgot-password`.

Authenticated APIs use `Authorization: Bearer <token>`. Dashboard data is at `GET /api/dashboard`; prediction is at `POST /api/predictions`. Faculty/admin can create attendance and marks. Downloadable PDF/CSV/XLSX reports are under `/api/reports/<format>`.
