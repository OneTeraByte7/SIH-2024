import math
import os
import secrets
import sqlite3
from datetime import date, datetime, timezone
from functools import wraps
from hmac import compare_digest

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'employee')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS geofence (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    radius_m REAL NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    attendance_date TEXT NOT NULL,
    check_in_at TEXT NOT NULL,
    check_in_lat REAL NOT NULL,
    check_in_lon REAL NOT NULL,
    check_out_at TEXT,
    check_out_lat REAL,
    check_out_lon REAL,
    UNIQUE (user_id, attendance_date)
);
CREATE TABLE IF NOT EXISTS leave_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Approved', 'Rejected')),
    created_at TEXT NOT NULL
);
"""


def get_db():
    if "db" not in g:
        connection = sqlite3.connect(current_app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def initialize_db():
    connection = sqlite3.connect(current_app.config["DATABASE"])
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA)
        connection.commit()
    finally:
        connection.close()


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def utc_today():
    return datetime.now(timezone.utc).date().isoformat()


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            return redirect(url_for("login"))
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def distance_meters(latitude, longitude, center_latitude, center_longitude):
    earth_radius_m = 6_371_000
    lat1 = math.radians(latitude)
    lat2 = math.radians(center_latitude)
    delta_lat = math.radians(center_latitude - latitude)
    delta_lon = math.radians(center_longitude - longitude)
    value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    value = min(1.0, max(0.0, value))
    return earth_radius_m * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def read_coordinates(payload):
    if not isinstance(payload, dict):
        return None
    if isinstance(payload.get("latitude"), bool) or isinstance(payload.get("longitude"), bool):
        return None
    try:
        latitude = float(payload.get("latitude"))
        longitude = float(payload.get("longitude"))
    except (TypeError, ValueError):
        return None
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        return None
    return latitude, longitude


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get(
            "DATABASE_PATH", os.path.join(app.instance_path, "attendance.sqlite3")
        ),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    )
    if test_config:
        app.config.update(test_config)

    with app.app_context():
        initialize_db()

    app.teardown_appcontext(close_db)

    @app.before_request
    def load_user_and_check_csrf():
        user_id = session.get("user_id")
        g.user = (
            get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if user_id
            else None
        )
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            expected = session.get("csrf_token", "")
            received = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
            if not expected or not compare_digest(expected, received):
                abort(400, description="Your form expired. Reload the page and try again.")

    @app.context_processor
    def inject_template_helpers():
        return {"csrf_token": csrf_token}

    @app.get("/")
    def index():
        if not get_db().execute("SELECT 1 FROM users WHERE role = 'admin' LIMIT 1").fetchone():
            return redirect(url_for("setup"))
        if g.user is None:
            return redirect(url_for("login"))

        db = get_db()
        today = utc_today()
        attendance = db.execute(
            "SELECT * FROM attendance WHERE user_id = ? AND attendance_date = ?",
            (g.user["id"], today),
        ).fetchone()
        fence = db.execute("SELECT * FROM geofence WHERE id = 1").fetchone()
        if g.user["role"] == "admin":
            stats = {
                "employees": db.execute(
                    "SELECT COUNT(*) FROM users WHERE role = 'employee'"
                ).fetchone()[0],
                "present": db.execute(
                    "SELECT COUNT(*) FROM attendance WHERE attendance_date = ?", (today,)
                ).fetchone()[0],
                "pending_leaves": db.execute(
                    "SELECT COUNT(*) FROM leave_requests WHERE status = 'Pending'"
                ).fetchone()[0],
            }
        else:
            stats = None
        return render_template("dashboard.html", attendance=attendance, fence=fence, stats=stats)

    @app.get("/healthz")
    def health_check():
        get_db().execute("SELECT 1").fetchone()
        return jsonify(status="ok")

    @app.route("/setup", methods=["GET", "POST"])
    def setup():
        db = get_db()
        has_admin = db.execute(
            "SELECT 1 FROM users WHERE role = 'admin' LIMIT 1"
        ).fetchone()
        if has_admin:
            return redirect(url_for("login"))
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            if not name or len(username) < 3 or len(password) < 10:
                flash("Enter your name, a username (at least 3 characters), and a password (at least 10 characters).", "error")
            else:
                db.execute(
                    "INSERT INTO users (name, username, password_hash, role, created_at) VALUES (?, ?, ?, 'admin', ?)",
                    (name, username, generate_password_hash(password), utc_now()),
                )
                db.commit()
                flash("Administrator account created. Sign in to continue.", "success")
                return redirect(url_for("login"))
        return render_template("setup.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if not get_db().execute("SELECT 1 FROM users WHERE role = 'admin' LIMIT 1").fetchone():
            return redirect(url_for("setup"))
        if g.user is not None:
            return redirect(url_for("index"))
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            if not name or len(username) < 3 or len(password) < 10:
                flash("Enter your name, a username (at least 3 characters), and a password (at least 10 characters).", "error")
            else:
                try:
                    get_db().execute(
                        "INSERT INTO users (name, username, password_hash, role, created_at) VALUES (?, ?, ?, 'employee', ?)",
                        (name, username, generate_password_hash(password), utc_now()),
                    )
                    get_db().commit()
                except sqlite3.IntegrityError:
                    flash("That username is already registered.", "error")
                else:
                    flash("Account created. Sign in to continue.", "success")
                    return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if not get_db().execute("SELECT 1 FROM users WHERE role = 'admin' LIMIT 1").fetchone():
            return redirect(url_for("setup"))
        if g.user is not None:
            return redirect(url_for("index"))
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                csrf_token()
                return redirect(url_for("index"))
            flash("Username or password is incorrect.", "error")
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/attendance")
    @login_required
    def attendance_history():
        if g.user["role"] == "admin":
            rows = get_db().execute(
                "SELECT attendance.*, users.name, users.username FROM attendance "
                "JOIN users ON users.id = attendance.user_id "
                "ORDER BY attendance_date DESC, check_in_at DESC LIMIT 200"
            ).fetchall()
        else:
            rows = get_db().execute(
                "SELECT attendance.*, users.name, users.username FROM attendance "
                "JOIN users ON users.id = attendance.user_id "
                "WHERE user_id = ? ORDER BY attendance_date DESC LIMIT 100",
                (g.user["id"],),
            ).fetchall()
        return render_template("attendance.html", rows=rows)

    @app.post("/api/attendance/<action>")
    @login_required
    def mark_attendance(action):
        if g.user["role"] != "employee":
            return jsonify(ok=False, message="Administrator accounts cannot mark employee attendance."), 403
        if action not in {"check-in", "check-out"}:
            abort(404)
        coordinates = read_coordinates(request.get_json(silent=True))
        if coordinates is None:
            return jsonify(ok=False, message="A valid device location is required."), 400
        latitude, longitude = coordinates
        db = get_db()
        fence = db.execute("SELECT * FROM geofence WHERE id = 1").fetchone()
        if fence is None:
            return jsonify(ok=False, message="The administrator has not configured a geofence yet."), 409
        distance = distance_meters(latitude, longitude, fence["latitude"], fence["longitude"])
        if distance > fence["radius_m"]:
            return jsonify(
                ok=False,
                message="You are outside the attendance area.",
                distance_m=round(distance),
            ), 403

        today = utc_today()
        now = utc_now()
        if action == "check-in":
            try:
                db.execute(
                    "INSERT INTO attendance (user_id, attendance_date, check_in_at, check_in_lat, check_in_lon) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (g.user["id"], today, now, latitude, longitude),
                )
                db.commit()
            except sqlite3.IntegrityError:
                return jsonify(ok=False, message="You have already checked in today."), 409
            return jsonify(ok=True, message="Check-in recorded.", timestamp=now)

        record = db.execute(
            "SELECT * FROM attendance WHERE user_id = ? AND attendance_date = ?",
            (g.user["id"], today),
        ).fetchone()
        if record is None:
            return jsonify(ok=False, message="Check in before checking out."), 409
        if record["check_out_at"] is not None:
            return jsonify(ok=False, message="You have already checked out today."), 409
        db.execute(
            "UPDATE attendance SET check_out_at = ?, check_out_lat = ?, check_out_lon = ? WHERE id = ?",
            (now, latitude, longitude, record["id"]),
        )
        db.commit()
        return jsonify(ok=True, message="Check-out recorded.", timestamp=now)

    @app.route("/admin/geofence", methods=["GET", "POST"])
    @admin_required
    def manage_geofence():
        db = get_db()
        if request.method == "POST":
            try:
                latitude = float(request.form.get("latitude", ""))
                longitude = float(request.form.get("longitude", ""))
                radius = float(request.form.get("radius_m", ""))
            except ValueError:
                flash("Enter valid numeric coordinates and radius.", "error")
            else:
                if (
                    not all(map(math.isfinite, (latitude, longitude, radius)))
                    or not -90 <= latitude <= 90
                    or not -180 <= longitude <= 180
                    or not 1 <= radius <= 100_000
                ):
                    flash("Coordinates must be valid; radius must be between 1 and 100,000 meters.", "error")
                else:
                    db.execute(
                        "INSERT INTO geofence (id, latitude, longitude, radius_m, updated_at) VALUES (1, ?, ?, ?, ?) "
                        "ON CONFLICT(id) DO UPDATE SET latitude = excluded.latitude, longitude = excluded.longitude, "
                        "radius_m = excluded.radius_m, updated_at = excluded.updated_at",
                        (latitude, longitude, radius, utc_now()),
                    )
                    db.commit()
                    flash("Attendance geofence saved.", "success")
                    return redirect(url_for("manage_geofence"))
        fence = db.execute("SELECT * FROM geofence WHERE id = 1").fetchone()
        return render_template("geofence.html", fence=fence)

    @app.route("/leaves", methods=["GET", "POST"])
    @login_required
    def leaves():
        db = get_db()
        if request.method == "POST":
            if g.user["role"] != "employee":
                abort(403)
            start_date = request.form.get("start_date", "")
            end_date = request.form.get("end_date", "")
            reason = request.form.get("reason", "").strip()
            try:
                start = date.fromisoformat(start_date)
                end = date.fromisoformat(end_date)
            except ValueError:
                flash("Choose valid start and end dates.", "error")
            else:
                if end < start or not reason:
                    flash("End date must be on or after start date, and a reason is required.", "error")
                else:
                    db.execute(
                        "INSERT INTO leave_requests (user_id, start_date, end_date, reason, created_at) VALUES (?, ?, ?, ?, ?)",
                        (g.user["id"], start.isoformat(), end.isoformat(), reason, utc_now()),
                    )
                    db.commit()
                    flash("Leave request submitted.", "success")
                    return redirect(url_for("leaves"))
        if g.user["role"] == "admin":
            rows = db.execute(
                "SELECT leave_requests.*, users.name, users.username FROM leave_requests "
                "JOIN users ON users.id = leave_requests.user_id ORDER BY created_at DESC"
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT leave_requests.*, users.name, users.username FROM leave_requests "
                "JOIN users ON users.id = leave_requests.user_id WHERE user_id = ? ORDER BY created_at DESC",
                (g.user["id"],),
            ).fetchall()
        return render_template("leaves.html", rows=rows)

    @app.post("/admin/leaves/<int:request_id>/<status>")
    @admin_required
    def update_leave(request_id, status):
        if status not in {"Approved", "Rejected"}:
            abort(404)
        result = get_db().execute(
            "UPDATE leave_requests SET status = ? WHERE id = ? AND status = 'Pending'",
            (status, request_id),
        )
        get_db().commit()
        if result.rowcount == 0:
            flash("That request is missing or has already been reviewed.", "error")
        else:
            flash(f"Leave request {status.lower()}.", "success")
        return redirect(url_for("leaves"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")