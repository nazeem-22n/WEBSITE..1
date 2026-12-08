import os
import tempfile
import unittest
from datetime import datetime
from urllib.parse import urlparse
from unittest.mock import patch


_test_directory = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = os.path.join(_test_directory.name, "test.sqlite")
os.environ["SECRET_KEY"] = "test-secret-key"

import app as career_app


class CareerPortalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        career_app.app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

    def setUp(self):
        with career_app.app.app_context():
            database = career_app.get_db()
            for table in (
                "selected_career_paths",
                "career_recommendations",
                "password_reset_tokens",
                "skills_interests",
                "educational_details",
                "student_credentials",
                "students",
            ):
                database.execute("DELETE FROM {}".format(table))
            database.commit()
        self.client = career_app.app.test_client()

    def post_with_csrf(self, client, path, data):
        with client.session_transaction() as session:
            data["csrf_token"] = session["csrf_token"]
        return client.post(path, data=data, follow_redirects=False)

    def register_student(self, client=None, name="Maya Chen", email="maya@example.edu"):
        client = client or self.client
        response = client.get("/register")
        self.assertEqual(response.status_code, 200)
        return self.post_with_csrf(client, "/register", {
            "name": name,
            "email": email,
            "mobile": "555-0101",
            "college_name": "North Star College",
            "password": "secure-passphrase",
            "confirm_password": "secure-passphrase",
        })

    def login_student(self, student_id, client=None, password="secure-passphrase"):
        client = client or self.client
        response = client.get("/login")
        self.assertEqual(response.status_code, 200)
        return self.post_with_csrf(client, "/login", {"student_id": student_id, "password": password})

    def enter_profile(self):
        response = self.client.get("/details")
        self.assertEqual(response.status_code, 200)
        response = self.post_with_csrf(self.client, "/details", {
            "name": "Maya Chen",
            "email": "maya@example.edu",
            "age": "20",
            "location": "Toronto",
            "education_level": "Undergraduate",
            "course_stream": "Computer Science",
            "college_name": "North Star College",
            "tenth_percentage": "88.5",
            "twelfth_percentage": "91",
            "current_cgpa": "8.7",
            "technical_skills": "Python, SQL",
            "non_technical_skills": "Communication, teamwork",
            "favourite_subjects": "Mathematics, Statistics",
            "areas_of_interest": "Data Science, analytics",
            "hobbies": "Reading and puzzles",
            "career_field": "Data Science",
            "sector_preference": "Private",
            "higher_education": "Yes",
            "career_goal": "Become a data scientist",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/profile")

    def test_registration_generates_student_id_and_hashes_password(self):
        response = self.register_student()
        self.assertEqual(response.status_code, 200)
        with career_app.app.app_context():
            student = career_app.get_db().execute(
                "SELECT student_id FROM students WHERE email = ?",
                ("maya@example.edu",),
            ).fetchone()
            credential = career_app.get_db().execute(
                "SELECT password_hash FROM student_credentials WHERE student_id = ?",
                (student["student_id"],),
            ).fetchone()
        self.assertRegex(student["student_id"], r"^CGP\d{7}$")
        self.assertTrue(career_app.check_password_hash(credential["password_hash"], "secure-passphrase"))
        self.assertNotEqual(credential["password_hash"], "secure-passphrase")
        self.assertIn(student["student_id"], response.get_data(as_text=True))

    def test_homepage_and_career_information_pages_render(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Discover your future career", response.get_data(as_text=True))
        self.register_student()
        student_id = "CGP{}001".format(datetime.now().year)
        self.login_student(student_id)
        dashboard = self.client.get("/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn('class="dashboard-globe"', dashboard.get_data(as_text=True))
        self.assertIn('class="globe-orbit globe-orbit-front"', dashboard.get_data(as_text=True))
        for path in ("/dashboard", "/careers", "/careers/data-science", "/resources"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_login_rejects_bad_password_and_protects_dashboard(self):
        self.client.get("/dashboard")
        with self.client.session_transaction() as session:
            self.assertNotIn("student_id", session)
        self.register_student()
        with career_app.app.app_context():
            student = career_app.get_db().execute(
                "SELECT student_id FROM students WHERE email = ?", ("maya@example.edu",)
            ).fetchone()
        bad_login = self.login_student(student["student_id"], password="incorrect-password")
        self.assertEqual(bad_login.status_code, 401)
        good_login = self.login_student(student["student_id"])
        self.assertEqual(good_login.status_code, 302)
        self.assertEqual(good_login.headers["Location"], "/dashboard")
        self.assertEqual(self.client.get("/dashboard").status_code, 200)

    def test_profile_precedes_recommendations_and_career_roadmap_is_personalized(self):
        self.register_student()
        with career_app.app.app_context():
            student = career_app.get_db().execute(
                "SELECT student_id FROM students WHERE email = ?", ("maya@example.edu",)
            ).fetchone()
        self.login_student(student["student_id"])
        self.enter_profile()

        profile = self.client.get("/profile")
        self.assertEqual(profile.status_code, 200)
        for value in ("Toronto", "Undergraduate", "Computer Science", "88.5", "91.0", "8.7",
                      "Python, SQL", "Communication, teamwork", "Mathematics, Statistics",
                      "Data Science, analytics", "Reading and puzzles", "Private",
                      "Become a data scientist"):
            self.assertIn(value, profile.get_data(as_text=True))

        recommendation_response = self.client.get("/recommendations")
        self.assertEqual(recommendation_response.status_code, 200)
        self.assertGreaterEqual(
            recommendation_response.get_data(as_text=True).count('class="recommend-card"'), 3
        )
        self.assertIn("Data Science", recommendation_response.get_data(as_text=True))
        with self.client.session_transaction() as session:
            csrf = session["csrf_token"]
        selection = self.client.post("/select-career", data={
            "csrf_token": csrf,
            "career_slug": "data-science",
        })
        self.assertEqual(selection.status_code, 302)
        roadmap = self.client.get("/flowchart")
        roadmap_html = roadmap.get_data(as_text=True)
        self.assertEqual(roadmap.status_code, 200)
        self.assertIn("Data Science career roadmap", roadmap_html)
        self.assertIn("SQL and data wrangling", roadmap_html)
        self.assertIn("Machine learning", roadmap_html)
        pdf = self.client.get("/flowchart.pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf.mimetype, "application/pdf")
        self.assertTrue(pdf.data.startswith(b"%PDF-"))
        with career_app.app.app_context():
            saved_flow = career_app.get_db().execute(
                "SELECT career_slug FROM selected_career_paths WHERE student_id = ?",
                (student["student_id"],),
            ).fetchone()
        self.assertEqual(saved_flow["career_slug"], "data-science")
        self.enter_profile()
        self.assertEqual(self.client.get("/flowchart").headers["Location"], "/recommendations")

    def test_student_cannot_access_another_students_profile(self):
        self.register_student()
        self.login_student("CGP{}001".format(datetime.now().year))
        self.enter_profile()
        other_client = career_app.app.test_client()
        self.register_student(other_client, name="Alex Rivera", email="alex@example.edu")
        with other_client.session_transaction() as session:
            other_csrf = session["csrf_token"]
        other_login = other_client.post("/login", data={
            "csrf_token": other_csrf,
            "student_id": "CGP{}002".format(datetime.now().year),
            "password": "secure-passphrase",
        })
        self.assertEqual(other_login.status_code, 302)
        response = other_client.get("/profile")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/details"))

    def test_csrf_and_logout(self):
        response = self.client.post("/register", data={"name": "No token"})
        self.assertEqual(response.status_code, 400)
        self.register_student()
        student_id = "CGP{}001".format(datetime.now().year)
        self.login_student(student_id)
        response = self.client.post("/logout")
        self.assertEqual(response.status_code, 400)
        response = self.post_with_csrf(self.client, "/logout", {})
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertNotIn("student_id", session)

    def test_password_reset_is_single_use_and_revokes_existing_sessions(self):
        self.register_student()
        student_id = "CGP{}001".format(datetime.now().year)
        self.login_student(student_id)
        recovery_client = career_app.app.test_client()
        recovery_client.get("/forgot-password")
        with recovery_client.session_transaction() as session:
            csrf = session["csrf_token"]
        with patch.dict(os.environ, {"PUBLIC_BASE_URL": "https://careers.example.edu"}):
            with patch.object(career_app, "send_password_reset_email", return_value=True) as send_email:
                response = recovery_client.post("/forgot-password", data={
                    "csrf_token": csrf,
                    "student_id": student_id,
                    "email": "maya@example.edu",
                })
        self.assertEqual(response.status_code, 302)
        reset_url = send_email.call_args.args[1]
        reset_path = urlparse(reset_url).path
        reset_page = recovery_client.get(reset_path)
        self.assertEqual(reset_page.status_code, 200)
        with recovery_client.session_transaction() as session:
            csrf = session["csrf_token"]
        response = recovery_client.post(reset_path, data={
            "csrf_token": csrf,
            "password": "another-secure-passphrase",
            "confirm_password": "another-secure-passphrase",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.assertEqual(self.login_student(student_id, password="secure-passphrase").status_code, 401)
        self.assertEqual(
            self.login_student(student_id, password="another-secure-passphrase").status_code,
            302,
        )
        self.assertEqual(recovery_client.get(reset_path).status_code, 400)

    def test_account_deletion_requires_password_and_removes_student_data(self):
        self.register_student()
        student_id = "CGP{}001".format(datetime.now().year)
        self.login_student(student_id)
        with self.client.session_transaction() as session:
            csrf = session["csrf_token"]
        response = self.client.post("/delete-account", data={
            "csrf_token": csrf,
            "password": "wrong-password",
            "confirmation": "DELETE",
        })
        self.assertEqual(response.status_code, 302)
        with career_app.app.app_context():
            student = career_app.get_db().execute(
                "SELECT student_id FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
        self.assertIsNotNone(student)
        with self.client.session_transaction() as session:
            csrf = session["csrf_token"]
        response = self.client.post("/delete-account", data={
            "csrf_token": csrf,
            "password": "secure-passphrase",
            "confirmation": "DELETE",
        })
        self.assertEqual(response.status_code, 302)
        with career_app.app.app_context():
            student = career_app.get_db().execute(
                "SELECT student_id FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
            credentials = career_app.get_db().execute(
                "SELECT student_id FROM student_credentials WHERE student_id = ?", (student_id,)
            ).fetchone()
        self.assertIsNone(student)
        self.assertIsNone(credentials)


if __name__ == "__main__":
    unittest.main()
