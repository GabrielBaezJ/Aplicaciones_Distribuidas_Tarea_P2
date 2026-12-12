import unittest

from cachelib import SimpleCache

from app import create_app


class AccessControlTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-key-not-for-production",
                "SESSION_TYPE": "cachelib",
                "SESSION_CACHELIB": SimpleCache(),
            }
        )
        self.client = self.app.test_client()

    def sign_in_as(self, roles):
        with self.client.session_transaction() as browser_session:
            browser_session["user"] = {
                "subject": "test-user",
                "username": "tester",
                "name": "Test User",
                "email": "test@example.test",
                "roles": roles,
            }

    def test_private_area_redirects_anonymous_user_to_login(self):
        response = self.client.get("/area-privada")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/auth/login"))

    def test_authenticated_user_can_open_private_area(self):
        self.sign_in_as(["user"])

        response = self.client.get("/area-privada")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Área privada".encode("utf-8"), response.data)

    def test_user_without_admin_role_gets_forbidden(self):
        self.sign_in_as(["user"])

        response = self.client.get("/administracion")

        self.assertEqual(response.status_code, 403)

    def test_admin_role_can_open_administration(self):
        self.sign_in_as(["user", "admin"])

        response = self.client.get("/administracion")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Panel de administración".encode("utf-8"), response.data)


if __name__ == "__main__":
    unittest.main()
