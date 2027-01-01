import unittest

from app.services.agnes_video_service import (
    AgnesVideoError,
    AgnesVideoService,
)


class AgnesVideoServiceTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.service = AgnesVideoService()
        self.service.api_key = "test-key-not-real"
        self.service.base_url = "https://example.invalid/v1"
        self.service.default_model = "agnes-video-2.5"

    async def test_missing_api_key_rejected(self):
        self.service.api_key = ""

        with self.assertRaises(AgnesVideoError):
            await self.service.create_video("Original anime scene")

    async def test_invalid_base_url_rejected(self):
        self.service.base_url = "http://example.invalid/v1"

        with self.assertRaises(AgnesVideoError):
            await self.service.create_video("Original anime scene")

    async def test_empty_prompt_rejected(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video("   ")

    async def test_unsupported_model_rejected(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                model="unknown-model",
            )

    async def test_unsupported_mode_rejected(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                mode="unknown",
            )

    async def test_invalid_duration_rejected(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                seconds="3",
            )

    async def test_invalid_resolution_rejected(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                size="4K",
            )

    async def test_flash_requires_720p(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                model="agnes-video-2.5-flash",
                size="1080P",
            )

    async def test_invalid_aspect_ratio_rejected(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                aspect_ratio="5:2",
            )

    async def test_text_mode_rejects_reference_media(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                mode="text",
                images=["https://example.invalid/image.png"],
            )

    async def test_keyframe_requires_at_least_one_frame(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                mode="keyframe",
            )

    async def test_keyframe_sends_aspect_ratio(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "video_id": "mock-keyframe-123",
            "status": "queued",
            "progress": 0,
        }

        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=response)

        with patch(
            "app.services.agnes_video_service.httpx.AsyncClient",
            return_value=client,
        ):
            result = await self.service.create_video(
                "Original anime keyframe scene",
                mode="keyframe",
                first_frame="mock-first-frame",
                aspect_ratio="16:9",
            )

        self.assertEqual(result["video_id"], "mock-keyframe-123")

        payload = client.post.await_args.kwargs["json"]
        self.assertEqual(payload["mode"], "keyframe")
        self.assertEqual(payload["aspect_ratio"], "16:9")
        self.assertEqual(payload["first_frame"], "mock-first-frame")

    async def test_reference_mode_requires_media(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                mode="reference",
            )

    async def test_flash_rejects_reference_videos(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                mode="reference",
                videos=["https://example.invalid/reference.mp4"],
                model="agnes-video-2.5-flash",
            )


    async def test_reference_rejects_multiple_videos(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                mode="reference",
                videos=[
                    "https://example.invalid/one.mp4",
                    "https://example.invalid/two.mp4",
                ],
            )

    async def test_reference_video_payload_uses_url_object(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "video_id": "mock-reference-video-123",
            "status": "queued",
            "progress": 0,
        }

        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=response)

        with patch(
            "app.services.agnes_video_service.httpx.AsyncClient",
            return_value=client,
        ):
            await self.service.create_video(
                "Original anime reference scene",
                mode="reference",
                videos=[" https://example.invalid/reference.mp4 "],
            )

        payload = client.post.await_args.kwargs["json"]
        self.assertEqual(
            payload["videos"],
            [{"url": "https://example.invalid/reference.mp4"}],
        )

    async def test_reference_rejects_empty_video_url(self):
        with self.assertRaises(AgnesVideoError):
            await self.service.create_video(
                "Original anime scene",
                mode="reference",
                videos=[""],
            )


    async def test_create_video_sends_expected_request(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "video_id": "mock-video-123",
            "status": "queued",
            "progress": 0,
        }

        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=response)

        with patch(
            "app.services.agnes_video_service.httpx.AsyncClient",
            return_value=client,
        ):
            result = await self.service.create_video(
                "Original anime battle scene"
            )

        self.assertEqual(result["video_id"], "mock-video-123")
        self.assertEqual(result["status"], "queued")

        args = client.post.await_args
        self.assertEqual(
            args.args[0],
            "https://example.invalid/v1/videos",
        )
        self.assertEqual(args.kwargs["json"]["model"], "agnes-video-2.5")
        self.assertEqual(
            args.kwargs["json"]["prompt"],
            "Original anime battle scene",
        )

    async def test_get_video_status_reads_response(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "status": " COMPLETED ",
            "progress": 100,
            "url": "  https://example.invalid/video.mp4  ",
            "error": None,
        }

        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.get = AsyncMock(return_value=response)

        with patch(
            "app.services.agnes_video_service.httpx.AsyncClient",
            return_value=client,
        ):
            result = await self.service.get_video_status(" mock-video-123 ")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["progress"], 100)
        self.assertEqual(
            result["video_url"],
            "https://example.invalid/video.mp4",
        )

        args = client.get.await_args
        self.assertEqual(
            args.args[0],
            "https://example.invalid/agnesapi",
        )
        self.assertEqual(
            args.kwargs["params"]["video_id"],
            "mock-video-123",
        )
        self.assertEqual(
            result["video_id"],
            "mock-video-123",
        )


    async def test_create_rejects_malformed_responses(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        invalid_responses = [
            [],
            {"video_id": ""},
            {"video_id": 123},
            {"video_id": "mock-id", "status": ""},
            {"video_id": "mock-id", "progress": 101},
            {"video_id": "mock-id", "progress": True},
        ]

        for body in invalid_responses:
            with self.subTest(response=body):
                response = MagicMock()
                response.status_code = 200
                response.json.return_value = body

                client = MagicMock()
                client.__aenter__ = AsyncMock(return_value=client)
                client.__aexit__ = AsyncMock(return_value=None)
                client.post = AsyncMock(return_value=response)

                with patch(
                    "app.services.agnes_video_service.httpx.AsyncClient",
                    return_value=client,
                ):
                    with self.assertRaises(AgnesVideoError):
                        await self.service.create_video(
                            "Original anime scene"
                        )

    async def test_status_rejects_malformed_responses(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        invalid_responses = [
            [],
            {"status": ""},
            {"status": None},
            {"status": "completed", "progress": 101},
            {"status": "completed", "progress": True},
            {"status": "completed", "url": ""},
            {"status": "completed", "url": 123},
            {"status": "completed", "error": 123},
            {"status": "completed", "error": []},
            {"status": "completed", "error": {}},
        ]

        for body in invalid_responses:
            with self.subTest(response=body):
                response = MagicMock()
                response.status_code = 200
                response.json.return_value = body

                client = MagicMock()
                client.__aenter__ = AsyncMock(return_value=client)
                client.__aexit__ = AsyncMock(return_value=None)
                client.get = AsyncMock(return_value=response)

                with patch(
                    "app.services.agnes_video_service.httpx.AsyncClient",
                    return_value=client,
                ):
                    with self.assertRaises(AgnesVideoError):
                        await self.service.get_video_status("mock-video-123")


    async def test_create_trims_response_video_id(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "video_id": "  mock-video-123  ",
            "status": "queued",
            "progress": 0,
        }

        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=response)

        with patch(
            "app.services.agnes_video_service.httpx.AsyncClient",
            return_value=client,
        ):
            result = await self.service.create_video("Original anime scene")

        self.assertEqual(result["video_id"], "mock-video-123")

    async def test_create_rejects_http_errors(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        for code in (401, 429, 500):
            with self.subTest(status_code=code):
                response = MagicMock()
                response.status_code = code

                client = MagicMock()
                client.__aenter__ = AsyncMock(return_value=client)
                client.__aexit__ = AsyncMock(return_value=None)
                client.post = AsyncMock(return_value=response)

                with patch(
                    "app.services.agnes_video_service.httpx.AsyncClient",
                    return_value=client,
                ):
                    with self.assertRaises(AgnesVideoError) as caught:
                        await self.service.create_video("Original anime scene")

                self.assertIn(str(code), str(caught.exception))
                self.assertNotIn("test-key-not-real", str(caught.exception))

    async def test_status_rejects_http_errors(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        for code in (401, 429, 500):
            with self.subTest(status_code=code):
                response = MagicMock()
                response.status_code = code

                client = MagicMock()
                client.__aenter__ = AsyncMock(return_value=client)
                client.__aexit__ = AsyncMock(return_value=None)
                client.get = AsyncMock(return_value=response)

                with patch(
                    "app.services.agnes_video_service.httpx.AsyncClient",
                    return_value=client,
                ):
                    with self.assertRaises(AgnesVideoError) as caught:
                        await self.service.get_video_status("mock-video-123")

                self.assertIn(str(code), str(caught.exception))
                self.assertNotIn("test-key-not-real", str(caught.exception))

    async def test_create_handles_network_failures(self):
        import httpx
        from unittest.mock import AsyncMock, MagicMock, patch

        failures = (
            httpx.TimeoutException("mock timeout"),
            httpx.ConnectError("mock connection failure"),
        )

        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                client = MagicMock()
                client.__aenter__ = AsyncMock(return_value=client)
                client.__aexit__ = AsyncMock(return_value=None)
                client.post = AsyncMock(side_effect=failure)

                with patch(
                    "app.services.agnes_video_service.httpx.AsyncClient",
                    return_value=client,
                ):
                    with self.assertRaises(AgnesVideoError) as caught:
                        await self.service.create_video("Original anime scene")

                self.assertEqual(
                    str(caught.exception),
                    "Agnes video request could not be completed",
                )
                self.assertNotIn("test-key-not-real", str(caught.exception))

    async def test_status_handles_network_failures(self):
        import httpx
        from unittest.mock import AsyncMock, MagicMock, patch

        failures = (
            httpx.TimeoutException("mock timeout"),
            httpx.ConnectError("mock connection failure"),
        )

        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                client = MagicMock()
                client.__aenter__ = AsyncMock(return_value=client)
                client.__aexit__ = AsyncMock(return_value=None)
                client.get = AsyncMock(side_effect=failure)

                with patch(
                    "app.services.agnes_video_service.httpx.AsyncClient",
                    return_value=client,
                ):
                    with self.assertRaises(AgnesVideoError) as caught:
                        await self.service.get_video_status("mock-video-123")

                self.assertEqual(
                    str(caught.exception),
                    "Agnes status request could not be completed",
                )
                self.assertNotIn("test-key-not-real", str(caught.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
