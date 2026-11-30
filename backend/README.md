# Flask API reference

The API is implemented in `app.py`. All routes are prefixed with `/api`. Unless marked **Public**, send the JWT returned by login in this header:

```http
Authorization: Bearer <access_token>
```

Tokens expire after eight hours. The API returns JSON unless an endpoint downloads a report.

## Authentication

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Public | Create an account and send an OTP when mail is configured. Required JSON: `name`, `email`, `password`, `role`. Student registration can also include `roll_number` and `department`. Passwords must be at least 10 characters. |
| `POST` | `/api/auth/verify-otp` | Public | Verify an account. JSON: `email`, `otp`. |
| `POST` | `/api/auth/login` | Public | Sign in. JSON: `email`, `password`. Returns `access_token` and public user details. |
| `POST` | `/api/auth/forgot-password` | Public | Accepts an email and returns a generic recovery response. Password reset email and reset flow are not implemented yet. |
| `GET` | `/api/me` | Authenticated | Return the signed-in user's public profile. |

In automated tests, the registration OTP is `123456`. For real email delivery, configure `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, and `MAIL_DEFAULT_SENDER` in the API environment.

## Dashboard and classroom data

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Return API status and server time. |
| `GET` | `/api/dashboard` | Authenticated | Return role-filtered student cards and summary KPIs. Student accounts see their own data; parents see linked students; faculty and administrators see the cohort. |
| `GET` | `/api/students?q=<text>&page=<n>&per_page=<n>` | Faculty, admin | Search by student name or roll number. Page size is capped at 100. |
| `GET` | `/api/subjects` | Authenticated | List available subjects. |
| `GET` | `/api/records?student_id=<id>` | Authenticated | Return attendance and marks visible to the user. Parents must request a linked student; students are scoped to their own records. |
| `POST` | `/api/attendance` | Faculty, admin | Create or update attendance. JSON: `student_id`, `subject_id`, `date` (`YYYY-MM-DD`), and `present` (boolean). |
| `POST` | `/api/marks` | Faculty, admin | Add a mark. JSON: `student_id`, `subject_id`, `kind`, `score`, and `maximum`. Score must be between zero and maximum. |

## Predictions, notifications, and reports

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/predictions` | Authenticated | Generate and store a risk prediction. JSON may include `student_id`; student and parent roles are limited to their own student or linked child. The result includes a risk level, probability, performance score, and recommendations. |
| `GET` | `/api/notifications` | Authenticated | List the current user's recent notifications. |
| `POST` | `/api/notifications` | Faculty, admin | Create a notification. JSON: `user_id`, `title`, `body`. |
| `GET` | `/api/reports/pdf?student_id=<id>` | Authenticated | Download a student PDF report. |
| `GET` | `/api/reports/csv?student_id=<id>` | Authenticated | Download a student CSV report. |
| `GET` | `/api/reports/xlsx?student_id=<id>` | Authenticated | Download a student Excel report. |

Student accounts download their own report. Parent accounts can download reports for linked students. Faculty and administrators must provide `student_id`.

## Example login request

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@smartclassroom.local","password":"ChangeMe123!"}'
```

## Database setup

The Flask application creates tables when it starts. Create demo records with:

```bash
flask --app app seed
```

The seed command exits without changes when the database already contains a user. Docker Compose runs this command before starting Gunicorn. Local development defaults to SQLite; Docker Compose configures PostgreSQL.
