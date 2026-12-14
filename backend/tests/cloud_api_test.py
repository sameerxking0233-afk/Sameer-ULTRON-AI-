import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core import security
from app.services import cloud_resource_service as cloud


class CloudAPITests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        from app.api.routes import memory
        memory.close()
        super().tearDownClass()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_data = cloud._DATA
        cloud._DATA = Path(self.temp.name) / "cloud_api_test.json"

        security._hits.clear()
        security._failed_hits.clear()

        self.token = "isolated-cloud-api-test-token"
        self.token_patch = patch.object(settings, "app_token", self.token)
        self.token_patch.start()

        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.token_patch.stop()
        cloud._DATA = self.old_data
        self.temp.cleanup()
        security._hits.clear()
        security._failed_hits.clear()

    def test_all_cloud_endpoints_require_authentication(self):
        requests = [
            ("GET", "/api/cloud/providers", None),
            ("GET", "/api/cloud/credits", None),
            ("POST", "/api/cloud/credits", {
                "provider": "aws", "amount": 10, "currency": "USD"
            }),
            ("POST", "/api/cloud/usage", {
                "provider": "aws", "amount": 1, "currency": "USD"
            }),
            ("PUT", "/api/cloud/budget", {
                "amount": 0, "currency": "USD"
            }),
            ("GET", "/api/cloud/summary", None),
        ]

        for method, url, payload in requests:
            response = self.client.request(
                method, url, json=payload
            )
            self.assertEqual(
                response.status_code, 401,
                f"{method} {url}: expected 401, got {response.status_code}"
            )

    def test_authenticated_cloud_workflow(self):
        headers = {"X-Ultron-Token": self.token}

        response = self.client.get(
            "/api/cloud/providers", headers=headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 6)

        response = self.client.get(
            "/api/cloud/credits", headers=headers
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.put(
            "/api/cloud/budget",
            headers=headers,
            json={"amount": 0, "currency": "USD"},
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/cloud/credits",
            headers=headers,
            json={"provider": "aws", "amount": 25, "currency": "USD"},
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/cloud/usage",
            headers=headers,
            json={
                "provider": "aws",
                "amount": 20,
                "currency": "USD",
                "description": "isolated test",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["credit_applied"], 20)
        self.assertEqual(response.json()["uncovered_amount"], 0)

        response = self.client.get(
            "/api/cloud/summary", headers=headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["usage_count"], 1)

    def test_zero_budget_blocks_uncovered_usage(self):
        headers = {"X-Ultron-Token": self.token}

        response = self.client.put(
            "/api/cloud/budget",
            headers=headers,
            json={"amount": 0, "currency": "USD"},
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/cloud/usage",
            headers=headers,
            json={"provider": "aws", "amount": 1, "currency": "USD"},
        )
        self.assertEqual(response.status_code, 400)

        summary = self.client.get(
            "/api/cloud/summary", headers=headers
        )
        self.assertEqual(summary.json()["usage_count"], 0)

    def test_invalid_provider_is_rejected(self):
        response = self.client.post(
            "/api/cloud/credits",
            headers={"X-Ultron-Token": self.token},
            json={
                "provider": "unknown-provider",
                "amount": 10,
                "currency": "USD",
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_invalid_expiry_formats_are_rejected_by_api(self):
        headers = {"X-Ultron-Token": self.token}
        for expiry in ("2026-W01-1", "2026-02-30", "2026-1-02"):
            with self.subTest(expires_on=expiry):
                response = self.client.post(
                    "/api/cloud/credits",
                    headers=headers,
                    json={
                        "provider": "aws",
                        "amount": 10,
                        "currency": "USD",
                        "expires_on": expiry,
                    },
                )
                self.assertEqual(response.status_code, 422)

    def test_invalid_currency_is_rejected(self):
        response = self.client.post(
            "/api/cloud/credits",
            headers={"X-Ultron-Token": self.token},
            json={
                "provider": "aws",
                "amount": 10,
                "currency": "INVALID",
            },
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
