import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from app import create_app


class ClassroomPowerAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = os.path.join(self.temp_dir.name, "test.db")
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "DATABASE": database_path,
                "ADMIN_USERNAME": "test-admin",
                "ADMIN_PASSWORD": "test-password",
            }
        )
        self.client = self.app.test_client()
        self.database_path = database_path

    def tearDown(self):
        self.temp_dir.cleanup()

    def submit_report(self):
        return self.client.post(
            "/report",
            data={
                "student_name": "Sam Student",
                "classroom": "B-204",
                "row_number": "Row 3",
                "description": "The socket has no power.",
            },
        )

    def get_reference(self):
        with closing(sqlite3.connect(self.database_path)) as database:
            return database.execute("SELECT reference FROM complaints").fetchone()[0]

    def test_student_can_report_and_check_status(self):
        response = self.submit_report()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"REPORT RECEIVED", response.data)

        reference = self.get_reference()
        status_response = self.client.post("/status", data={"reference": reference.lower()})
        self.assertEqual(status_response.status_code, 200)
        self.assertIn(b"Pending", status_response.data)
        self.assertIn(b"B-204", status_response.data)

    def test_admin_can_update_complaint_status(self):
        self.submit_report()
        with self.client:
            response = self.client.post(
                "/admin/login",
                data={"username": "test-admin", "password": "test-password"},
                follow_redirects=True,
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"TOTAL COMPLAINTS", response.data)

            response = self.client.post(
                "/admin/complaints/1/status",
                data={"status": "In Progress"},
                follow_redirects=True,
            )
            self.assertIn(b"In Progress", response.data)

        status_response = self.client.post(
            "/status", data={"reference": self.get_reference()}
        )
        self.assertIn(b"In Progress", status_response.data)

    def test_admin_dashboard_requires_login(self):
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login", response.headers["Location"])

    def test_invalid_report_is_not_saved(self):
        response = self.client.post(
            "/report",
            data={
                "student_name": "Sam Student",
                "classroom": "B-204",
                "row_number": "",
                "description": "The socket has no power.",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Please complete every field", response.data)
        with closing(sqlite3.connect(self.database_path)) as database:
            count = database.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()