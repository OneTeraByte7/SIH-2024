import os
import re
import tempfile
import unittest

from CODES.attendance_portal.app import create_app


class AttendancePortalTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = os.path.join(self.temp_dir.name, "test.sqlite3")
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DATABASE": database,
        })
        self.client = self.app.test_client()
        self.setup_admin()
        self.create_employee()
        self.login_employee()
        self.save_fence()

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf(self, response):
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def setup_admin(self):
        page = self.client.get("/setup")
        response = self.client.post("/setup", data={
            "csrf_token": self.csrf(page),
            "name": "Admin User",
            "username": "admin",
            "password": "long-admin-password",
        })
        self.assertEqual(response.status_code, 302)

    def create_employee(self):
        page = self.client.get("/register")
        response = self.client.post("/register", data={
            "csrf_token": self.csrf(page),
            "name": "Test Employee",
            "username": "worker",
            "password": "long-worker-password",
        })
        self.assertEqual(response.status_code, 302)

    def login_employee(self):
        page = self.client.get("/login")
        response = self.client.post("/login", data={
            "csrf_token": self.csrf(page),
            "username": "worker",
            "password": "long-worker-password",
        })
        self.assertEqual(response.status_code, 302)

    def save_fence(self):
        self.client.post("/logout", data={"csrf_token": self.token_from_session()})
        page = self.client.get("/login")
        self.client.post("/login", data={
            "csrf_token": self.csrf(page),
            "username": "admin",
            "password": "long-admin-password",
        })
        page = self.client.get("/admin/geofence")
        response = self.client.post("/admin/geofence", data={
            "csrf_token": self.csrf(page),
            "latitude": "18.5204",
            "longitude": "73.8567",
            "radius_m": "500",
        })
        self.assertEqual(response.status_code, 302)
        self.client.post("/logout", data={"csrf_token": self.token_from_session()})
        self.login_employee()

    def token_from_session(self):
        with self.client.session_transaction() as session:
            return session["csrf_token"]

    def mark(self, action, latitude=18.5204, longitude=73.8567):
        token = self.token_from_session()
        return self.client.post(
            f"/api/attendance/{action}",
            json={"latitude": latitude, "longitude": longitude},
            headers={"X-CSRF-Token": token},
        )

    def test_check_in_and_check_out_create_one_complete_record(self):
        check_in = self.mark("check-in")
        check_out = self.mark("check-out")
        self.assertEqual(check_in.status_code, 200)
        self.assertTrue(check_in.json["ok"])
        self.assertEqual(check_out.status_code, 200)
        self.assertTrue(check_out.json["ok"])
        history = self.client.get("/attendance")
        self.assertIn(b"Complete", history.data)

    def test_server_rejects_outside_geofence(self):
        response = self.mark("check-in", latitude=19.0, longitude=74.0)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(response.json["ok"])

    def test_duplicate_check_in_is_rejected(self):
        self.assertEqual(self.mark("check-in").status_code, 200)
        duplicate = self.mark("check-in")
        self.assertEqual(duplicate.status_code, 409)

    def test_check_out_requires_check_in(self):
        response = self.mark("check-out")
        self.assertEqual(response.status_code, 409)

    def test_invalid_coordinates_are_rejected(self):
        response = self.mark("check-in", latitude=91, longitude=20)
        self.assertEqual(response.status_code, 400)

    def test_boolean_coordinates_are_rejected(self):
        response = self.client.post(
            "/api/attendance/check-in",
            json={"latitude": True, "longitude": 73.8567},
            headers={"X-CSRF-Token": self.token_from_session()},
        )
        self.assertEqual(response.status_code, 400)

    def test_api_mutations_require_csrf_token(self):
        response = self.client.post(
            "/api/attendance/check-in",
            json={"latitude": 18.5204, "longitude": 73.8567},
        )
        self.assertEqual(response.status_code, 400)

    def test_health_check_reports_database_ready(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})

    def test_employee_cannot_open_geofence_admin(self):
        response = self.client.get("/admin/geofence")
        self.assertEqual(response.status_code, 403)

    def test_leave_request_can_be_reviewed_by_admin(self):
        page = self.client.get("/leaves")
        response = self.client.post("/leaves", data={
            "csrf_token": self.csrf(page),
            "start_date": "2026-12-28",
            "end_date": "2026-12-29",
            "reason": "Personal appointment",
        })
        self.assertEqual(response.status_code, 302)
        self.client.post("/logout", data={"csrf_token": self.token_from_session()})
        page = self.client.get("/login")
        self.client.post("/login", data={
            "csrf_token": self.csrf(page),
            "username": "admin",
            "password": "long-admin-password",
        })
        inbox = self.client.get("/leaves")
        self.assertIn(b"Personal appointment", inbox.data)
        with self.app.app_context():
            from CODES.attendance_portal.app import get_db
            request_id = get_db().execute("SELECT id FROM leave_requests").fetchone()["id"]
        approved = self.client.post(
            f"/admin/leaves/{request_id}/Approved",
            data={"csrf_token": self.token_from_session()},
        )
        self.assertEqual(approved.status_code, 302)
        self.assertIn(b"Approved", self.client.get("/leaves").data)


if __name__ == "__main__":
    unittest.main()