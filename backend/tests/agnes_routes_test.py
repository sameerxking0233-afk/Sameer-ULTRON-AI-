import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core import security
from app.api import routes


class AgnesRoutesTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        routes.memory.close()
        super().tearDownClass()

    def setUp(self):
        security._hits.clear()
        security._failed_hits.clear()

        self.token = "isolated-agnes-route-test-token"
        self.token_patch = patch.object(settings, "app_token", self.token)
        self.token_patch.start()

        self.client = TestClient(app)
        self.headers = {"X-Ultron-Token": self.token}

    def tearDown(self):
        self.client.close()
        self.token_patch.stop()
        security._hits.clear()
        security._failed_hits.clear()

    def test_agnes_create_requires_authentication(self):
        response = self.client.post(
            "/api/agnes/video/create",
            json={"prompt": "Original anime scene"},
        )
        self.assertEqual(response.status_code, 401)

    def test_agnes_status_requires_authentication(self):
        response = self.client.get(
            "/api/agnes/video/status",
            params={"video_id": "test-video-id"},
        )
        self.assertEqual(response.status_code, 401)

    def test_create_rejects_empty_prompt(self):
        response = self.client.post(
            "/api/agnes/video/create",
            headers=self.headers,
            json={"prompt": ""},
        )
        self.assertEqual(response.status_code, 422)

    def test_create_rejects_unsupported_model(self):
        response = self.client.post(
            "/api/agnes/video/create",
            headers=self.headers,
            json={
                "prompt": "Original anime scene",
                "model": "unknown-model",
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_create_rejects_invalid_media_inputs(self):
        invalid_payloads = [
            {"prompt": "   "},
            {
                "prompt": "Keyframe test",
                "mode": "keyframe",
                "first_frame": "   ",
            },
            {
                "prompt": "Reference test",
                "mode": "reference",
                "images": [""],
            },
            {
                "prompt": "Reference test",
                "mode": "reference",
                "images": ["mock-image"] * 9,
            },
            {
                "prompt": "Reference test",
                "mode": "reference",
                "audios": ["mock-audio"] * 4,
            },
            {
                "prompt": "Reference test",
                "mode": "reference",
                "videos": ["mock-video-1", "mock-video-2"],
            },
            {
                "prompt": "Keyframe test",
                "mode": "keyframe",
                "last_frame": "x" * 8193,
            },
        ]

        for payload in invalid_payloads:
            with self.subTest(payload_keys=list(payload)):
                response = self.client.post(
                    "/api/agnes/video/create",
                    headers=self.headers,
                    json=payload,
                )
                self.assertEqual(response.status_code, 422)

    def test_create_calls_agnes_service(self):
        expected = {
            "success": True,
            "video_id": "mock-video-123",
            "status": "queued",
        }

        with patch.object(
            routes.agnes_video,
            "create_video",
            new_callable=AsyncMock,
            return_value=expected,
        ) as mocked:
            response = self.client.post(
                "/api/agnes/video/create",
                headers=self.headers,
                json={
                    "prompt": "Original anime battle scene",
                    "mode": "text",
                    "seconds": "8",
                    "size": "720P",
                    "aspect_ratio": "9:16",
                    "model": "agnes-video-2.5-flash",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        mocked.assert_awaited_once_with(
            prompt="Original anime battle scene",
            mode="text",
            seconds="8",
            size="720P",
            aspect_ratio="9:16",
            model="agnes-video-2.5-flash",
            first_frame=None,
            last_frame=None,
            images=None,
            audios=None,
            videos=None,
        )

    def test_status_calls_agnes_service(self):
        expected = {
            "success": True,
            "video_id": "mock-video-123",
            "status": "completed",
            "video_url": "https://example.invalid/video.mp4",
        }

        with patch.object(
            routes.agnes_video,
            "get_video_status",
            new_callable=AsyncMock,
            return_value=expected,
        ) as mocked:
            response = self.client.get(
                "/api/agnes/video/status",
                headers=self.headers,
                params={
                    "video_id": "mock-video-123",
                    "model": "agnes-video-2.5",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        mocked.assert_awaited_once_with(
            "mock-video-123",
            "agnes-video-2.5",
        )

    def test_status_rejects_missing_video_id(self):
        response = self.client.get(
            "/api/agnes/video/status",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
