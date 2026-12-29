import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core import security
from app.api import routes


class CodingRoomRoutesTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        routes.memory.close()
        super().tearDownClass()

    def setUp(self):
        security._hits.clear()
        security._failed_hits.clear()
        self.token = "isolated-coding-room-test-token"
        self.token_patch = patch.object(settings, "app_token", self.token)
        self.token_patch.start()
        self.client = TestClient(app)
        self.headers = {"X-Ultron-Token": self.token}

    def tearDown(self):
        self.client.close()
        self.token_patch.stop()
        security._hits.clear()
        security._failed_hits.clear()

    def test_tree_requires_authentication(self):
        response = self.client.get("/api/coding-room/tree")
        self.assertEqual(response.status_code, 401)

    def test_tree_opens_with_valid_token(self):
        response = self.client.get(
            "/api/coding-room/tree",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["path"], ".")
        self.assertIn("entries", payload)
        self.assertIsInstance(payload["entries"], list)

    def test_file_requires_authentication(self):
        response = self.client.get(
            "/api/coding-room/file",
            params={"path": "README.md"},
        )
        self.assertEqual(response.status_code, 401)

    def test_sensitive_file_is_forbidden(self):
        response = self.client.get(
            "/api/coding-room/file",
            headers=self.headers,
            params={"path": ".env"},
        )
        self.assertEqual(response.status_code, 403)

    def test_parent_directory_traversal_is_rejected(self):
        response = self.client.get(
            "/api/coding-room/tree",
            headers=self.headers,
            params={"path": "../"},
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
