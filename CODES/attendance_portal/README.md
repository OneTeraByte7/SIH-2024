# Fieldclock Attendance Portal

Fieldclock is a Flask application for recording on-site employee attendance and managing leave requests. Employees can check in and out from a browser using device location, view their attendance history, and submit leave. Administrators configure the worksite geofence, review team attendance, and approve or reject leave requests.

The repository's main, GitHub-facing project overview is [../../README.md](../../README.md). It includes the full use case, project structure, prerequisites, security limitations, and license details.

## Requirements

- Python 3.10 or newer.
- Browser location permission. Geolocation works on `localhost`; public sites need HTTPS.
- Internet access for the OpenStreetMap tile layer and remotely hosted fonts. The application and database run locally.

## Install and Run

Run from the repository root.

### Windows PowerShell

```powershell
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r .\CODES\attendance_portal\requirements.txt
& .\.venv\Scripts\python.exe .\CODES\attendance_portal\app.py
```

### macOS or Linux

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r CODES/attendance_portal/requirements.txt
python CODES/attendance_portal/app.py
```

Open **http://127.0.0.1:5000**. Flask creates the SQLite database automatically at `CODES/attendance_portal/instance/attendance.sqlite3`.

For local configuration, copy `.env.example` to `.env` at the repository root and edit it with a private `SECRET_KEY`. The app loads that file automatically. `.env` is ignored by Git; never commit it. On Render, use service environment variables instead.

## First Run

1. Create the first administrator account on the setup page. There are no default credentials.
2. Sign in, open **Geofence**, set the worksite center and radius, and save it. Coordinates can be entered directly or selected by clicking the map.
3. Employees register from the sign-in page and then sign in to use the attendance and leave pages.
4. Administrators use the attendance and leave sections to review team records and requests.

## Attendance Behavior

- The browser sends the device's current coordinates only when the employee presses check-in or check-out.
- The server validates coordinate ranges and calculates distance from the saved geofence. The browser does not decide whether a check-in is accepted.
- Each employee can have one attendance record per UTC calendar date. A second check-in is rejected; check-out requires an open check-in and can only be recorded once.
- Timestamps and attendance dates use UTC.
- Location is not continuously collected in the background.

## Configuration

| Environment variable | Description | Default |
| --- | --- | --- |
| `SECRET_KEY` | Persistent Flask session signing key. Set a long random value outside source control for deployment. | Random on each process start |
| `DATABASE_PATH` | SQLite file path. | `CODES/attendance_portal/instance/attendance.sqlite3` |
| `COOKIE_SECURE` | Set to `1` when the app is served over HTTPS. | `0` |
| `FLASK_DEBUG` | Set to `1` for local development debugging only. | Disabled |

Without a configured `SECRET_KEY`, the app generates a new key each time it starts, which invalidates existing sessions after a restart. This default is convenient for local use, not deployment. Store local values in the ignored root `.env`; configure deployed values in Render's environment settings.

## Tests

From the repository root:

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s .\CODES\attendance_portal\tests -v
```

The workflow tests cover account creation, sign-in, geofence decisions, check-in/out state, CSRF, role restrictions, and leave review.

## Deploy to Render

The repository-root [`render.yaml`](../../render.yaml) deploys this app from this folder using Gunicorn. Push the project to GitHub, then create a new Blueprint in Render and connect the repository. The blueprint configures the service health check, HTTPS-only session cookies, generated `SECRET_KEY`, and SQLite path on a persistent disk.

The blueprint uses a paid Render service and persistent disk; check Render pricing before deploying. After deployment, open the assigned HTTPS URL, create the first administrator, and configure the geofence. Keep public signup in mind: anyone who can reach the site can register. Review [the root README safety notes](../../README.md#limitations-and-safety) before sharing the deployment.

## Safety and Deployment Notes

- Browser-provided coordinates can be inaccurate or spoofed. Server-side distance calculation validates submitted coordinates but does not prove physical presence. Do not treat this app as the sole authority for payroll or disciplinary decisions.
- Employee registration is open to anyone who can reach the site. Add invitations or administrator approval and connect a trusted identity provider before organizational deployment.
- SQLite targets local development and modest single-instance use. Evaluate a managed database and deployment architecture for multiple instances or higher write volume.
- Do not expose Flask's development server to the public internet. Production use requires HTTPS, a production WSGI server, persistent secrets, backups, access controls, and a security review.

This application is licensed under the MIT License; see [../../LICENSE](../../LICENSE).