<div align="center">
	<img src="CODES/attendance_portal/static/favicon.svg" width="72" height="72" alt="Fieldclock mark">
	<h1>Fieldclock</h1>
	<p><strong>Attendance for teams on the move.</strong><br>Location-aware check-in, shift records, and leave management in one lightweight web app.</p>
	<p>
		<a href="CODES/attendance_portal/README.md">Application guide</a> ·
		<a href="#quick-start">Quick start</a> ·
		<a href="#how-it-works">How it works</a> ·
		<a href="#limitations-and-safety">Safety notes</a> ·
		<a href="LICENSE">MIT License</a>
	</p>
	<p>
		<img src="https://img.shields.io/badge/Python-3.10%2B-284b3d?style=flat-square&logo=python&logoColor=white" alt="Python 3.10 or newer">
		<img src="https://img.shields.io/badge/Flask-3.x-19372c?style=flat-square&logo=flask&logoColor=white" alt="Flask 3">
		<img src="https://img.shields.io/badge/Database-SQLite-d7ed9f?style=flat-square&logo=sqlite&logoColor=19372c" alt="SQLite database">
		<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-e27d5c?style=flat-square" alt="MIT License"></a>
	</p>
</div>

---

Fieldclock is a small-team attendance and leave portal for work performed at a known site. An administrator sets a worksite boundary; employees can record a check-in or check-out from a browser; supervisors can review attendance and leave requests.

**The active app is a Flask + SQLite project** in [`CODES/attendance_portal/`](CODES/attendance_portal/). No MongoDB service, Node.js build, or frontend compilation is needed.

## At A Glance

| Employees | Administrators | Under the hood |
| --- | --- | --- |
| Check in/out with device location | Set the site center and radius | Flask server-rendered web app |
| Review personal attendance | View team attendance records | SQLite, initialized automatically |
| Submit leave and track status | Approve or reject leave | Responsive HTML, CSS, and JavaScript |

## Screenshots

### Employee experience

<p align="center">
  <img src="docs/screenshots/Screenshot%202027-01-01%20124947.png" alt="Employee attendance overview" width="49%">
  <img src="docs/screenshots/Screenshot%202027-01-01%20125005.png" alt="Employee attendance history" width="49%">
</p>

<p align="center">
  <strong>Employee overview</strong> &nbsp;&nbsp; | &nbsp;&nbsp; <strong>Attendance history</strong>
</p>

<p align="center">
  <img src="docs/screenshots/Screenshot%202027-01-01%20125026.png" alt="Employee leave request page" width="49%">
</p>

<p align="center"><strong>Leave requests</strong></p>

### Administrator experience

<p align="center">
  <img src="docs/screenshots/Screenshot%202027-01-01%20125114.png" alt="Administrator dashboard" width="49%">
  <img src="docs/screenshots/Screenshot%202027-01-01%20125136.png" alt="Administrator leave inbox" width="49%">
</p>

<p align="center">
  <strong>Administrator dashboard</strong> &nbsp;&nbsp; | &nbsp;&nbsp; <strong>Leave inbox</strong>
</p>

<p align="center">
  <img src="docs/screenshots/Screenshot%202027-01-01%20125300.png" alt="Geofence configuration map" width="49%">
</p>

<p align="center"><strong>Geofence configuration</strong></p>

<details>
<summary><strong>Contents</strong></summary>

- [Use case](#use-case)
- [Features](#features)
- [Screenshots](#screenshots)
- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [First-run checklist](#first-run-checklist)
- [Deploy to Render](#deploy-to-render)
- [Configuration](#configuration)
- [Tests](#tests)
- [Project structure](#project-structure)
- [Limitations and safety](#limitations-and-safety)
- [License](#license)

</details>

## Use Case

A small organization wants a straightforward attendance record for employees who work at a particular office, site, or field location. The administrator configures a center point and permitted radius. An employee signs in, grants location access, and requests check-in or check-out. The server checks the submitted coordinates against the saved boundary before recording attendance. Leave requests and supervisor decisions live in the same app.

Fieldclock requests location **only when an employee initiates check-in or check-out**. It does not continuously track employees in the background.

## Features

### Employee workspace

- Self-registration and password-based sign-in.
- Location-checked check-in and check-out with visible success/error feedback.
- Attendance history with recorded times and submitted coordinates.
- Leave request submission and status tracking.

### Administrator workspace

- First-run administrator setup.
- Map-based geofence configuration: click the map or enter coordinates and set a radius.
- Team attendance overview and attendance records.
- Leave inbox with approve/reject actions.

### Application safeguards

- Geofence distance is calculated on the server; the browser cannot mark itself as inside the fence.
- Passwords are stored as Werkzeug password hashes.
- Role checks protect administrator pages; CSRF checks protect state-changing requests.
- One attendance record per employee per UTC calendar date. A check-out requires an open check-in.
- SQLite data is created locally and excluded from Git.

## How It Works

```mermaid
flowchart LR
		A[Administrator sets site boundary] --> B[Employee signs in]
		B --> C[Employee requests check-in or check-out]
		C --> D[Browser asks for current location]
		D --> E[Flask validates coordinates and geofence]
		E -->|Inside boundary| F[(SQLite attendance record)]
		E -->|Outside / invalid| G[Request rejected with explanation]
		F --> H[Employee history and admin team view]
		B --> I[Employee submits leave request]
		I --> J[Administrator reviews request]
```

Coordinates come from the employee's browser/device and can be inaccurate or manipulated. The server validates the submitted location against the configured circle, but this is not proof of physical presence; see [Limitations and Safety](#limitations-and-safety).

## Quick Start

### Requirements

- Python 3.10 or newer.
- A browser that supports geolocation. Location permission is required to check in/out.
- Internet access for the OpenStreetMap basemap and hosted fonts. The application and database run locally.

Browser geolocation is available on `localhost`. A deployed website must use HTTPS.

### Windows · PowerShell

Run from the repository root:

```powershell
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r .\CODES\attendance_portal\requirements.txt
& .\.venv\Scripts\python.exe .\CODES\attendance_portal\app.py
```

### macOS · Linux

Run from the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r CODES/attendance_portal/requirements.txt
python CODES/attendance_portal/app.py
```

Then open **[http://127.0.0.1:5000](http://127.0.0.1:5000)**. Stop the development server with `Ctrl+C`.

For local secrets and settings, copy the example file and edit the copy:

```bash
cp .env.example .env
```

In PowerShell, use `Copy-Item .env.example .env`. Set a private random `SECRET_KEY` in `.env`; never commit `.env` or paste its contents into an issue or chat. The root `.gitignore` excludes it. On Render, configure secrets in the service environment instead; the Blueprint generates `SECRET_KEY` automatically.

## First-Run Checklist

1. Create the first administrator account. No default username or password is provided.
2. Sign in and open **Geofence**.
3. Set the site center and radius, then save. You can click the map to place the center.
4. Share the registration link with employees; they can create their own accounts from the sign-in page.
5. Employees allow browser location access when they choose **Check in** or **Check out**.
6. Use **Attendance** and **Leave inbox** to review team activity.

The database is created at `CODES/attendance_portal/instance/attendance.sqlite3`. It contains account and attendance data. Keep it backed up if those records matter; do not commit it to Git.

## Deploy to Render

The repository includes a [`render.yaml`](render.yaml) Blueprint. It deploys only `CODES/attendance_portal/`, serves the Flask app with Gunicorn, checks `/healthz`, generates a persistent session secret, and stores SQLite at `/var/data/attendance.sqlite3` on a persistent disk.

> [!NOTE]
> This Blueprint uses a **paid Render web service and persistent disk** so attendance data survives restarts and new deploys. Confirm current Render pricing before creating the service. Do not switch to an ephemeral filesystem for real attendance records.

1. Create a GitHub repository and push this project to it. The repo must include the root `render.yaml` and `CODES/attendance_portal/` files.
2. In Render, choose **New → Blueprint**, connect the GitHub repository, and deploy the `render.yaml` blueprint.
3. Wait for the service health check to pass. Render assigns a `*.onrender.com` URL; open it and complete first-run administrator setup.
4. Configure the geofence before employee check-in. Use HTTPS and set up a backup plan for the persistent SQLite database.

The Blueprint sets `SECRET_KEY`, `DATABASE_PATH`, and `COOKIE_SECURE` for you. The database disk persists across deploys, but it is not a substitute for backups. Keep the repository private until the legacy prototype files and embedded credentials described below have been removed or rotated.

Render builds from a GitHub repository, so commit and push the source before creating the Blueprint. The [application guide](CODES/attendance_portal/README.md) has local run and test instructions.

## Configuration

The app loads `.env` automatically for local development. All settings are optional locally; set a persistent secret for deployment. Render receives its settings from the Blueprint/service environment.

| Variable | Purpose | Default |
| --- | --- | --- |
| `SECRET_KEY` | Flask session signing secret | Randomly generated at process start |
| `DATABASE_PATH` | SQLite database file | `CODES/attendance_portal/instance/attendance.sqlite3` |
| `COOKIE_SECURE` | Set to `1` to mark session cookies HTTPS-only | `0` |
| `FLASK_DEBUG` | Set to `1` for local debugging only | Disabled |

Example local `.env` file (replace the secret with a private random value):

```dotenv
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_PATH=CODES/attendance_portal/instance/attendance.sqlite3
COOKIE_SECURE=0
```

Without `SECRET_KEY`, each restart creates a new key and signs out existing sessions. Never put a real secret in the README or commit it to source control.

## Tests

From the repository root:

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s .\CODES\attendance_portal\tests -v
```

The workflow suite covers setup, registration, geofence decisions, check-in/out state, invalid coordinates, CSRF, administrator access, and leave review.

## Project Structure

```text
.
├── README.md                         # This project overview
├── LICENSE                           # MIT License
├── .gitignore                        # Excludes local secrets, environments, and databases
├── render.yaml                       # Render Blueprint deployment
├── CODES/
│   └── attendance_portal/            # Active, runnable application
│       ├── app.py                    # Flask routes, SQLite schema, business rules
│       ├── requirements.txt          # Python dependency
│       ├── templates/                # Employee and administrator pages
│       ├── static/                   # UI styles, map, and browser behavior
│       ├── tests/                    # Automated workflow tests
│       └── instance/                 # Local SQLite database, created at runtime
```

Earlier face-recognition, GPS, and geofence experiments are also present in this repository from prior work. They are not part of the active portal, use different data models, and need a separate review for credentials and personal data. See the [application guide](CODES/attendance_portal/README.md) for app-specific instructions.

## Limitations and Safety

> [!IMPORTANT]
> Device/browser coordinates can be inaccurate or spoofed. A successful geofence check validates the submitted coordinates, **not the employee's identity or physical presence**. Do not use this app as the sole basis for payroll, discipline, or other high-impact decisions.

- Employee registration is open to anyone who can reach the site. Before organizational use, add invitations or administrator approval and integrate a trusted identity provider.
- SQLite is intended for local development and modest single-instance use. Consider a managed database and deployment architecture for multiple instances, higher write volume, or availability requirements.
- Public registration means anyone who can reach a deployed site can create an employee account. Keep the deployment private or add invitation/approval controls before sharing it publicly.
- Attendance dates and times use UTC. Local shift schedules, breaks, overtime, and payroll calculations are not implemented.
- The included Flask server is for development. Do not expose it directly to the public internet. A real deployment needs HTTPS, a production WSGI server, persistent secrets, backups, access controls, and a security review.
- Earlier prototype files in `All Prev codes/` contain embedded API credentials and the archive may include personal data. Rotate those credentials and exclude or sanitize the legacy data before making the repository public.
- Map tiles and fonts are fetched from external providers. Review their terms and privacy practices before organizational deployment.

## License

Released under the [MIT License](LICENSE). It permits reuse, modification, and redistribution while retaining the copyright and license notice. Confirm that you have the right to license all included material before publishing or redistributing the repository.