import unittest
from unittest.mock import AsyncMock

from pydantic import ValidationError

from app.models.schemas import AgentRequest
from app.services.agents_service import AgentsService


class AgentsServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = AgentsService()

    def test_six_agents_are_registered(self):
        agents = self.service.list_agents()
        ids = [agent["id"] for agent in agents]

        self.assertEqual(len(ids), 6)
        self.assertEqual(len(set(ids)), 6)
        self.assertIn("doom", ids)

    def test_doom_has_coding_specialist_role(self):
        doom = next(
            agent for agent in self.service.list_agents()
            if agent["id"] == "doom"
        )

        self.assertEqual(doom["name"], "DOOM")
        self.assertIn("कोडिंग", doom["role"])

    async def test_doom_uses_its_prompt_and_preserves_history(self):
        brain = AsyncMock()
        brain.complete.return_value = "Coding help"

        history = [{"role": "user", "content": "Previous question"}]

        result = await self.service.ask(
            "doom", "Fix this Python code", brain, history
        )

        self.assertEqual(result, "Coding help")
        messages = brain.complete.await_args.args[0]

        self.assertIn("Coding Specialist", messages[0]["content"])
        self.assertIn("Python", messages[0]["content"])
        self.assertEqual(messages[1], history[0])
        self.assertEqual(
            messages[2],
            {"role": "user", "content": "Fix this Python code"},
        )

    async def test_unknown_agent_is_rejected(self):
        brain = AsyncMock()

        with self.assertRaises(ValueError):
            await self.service.ask("unknown", "Hello", brain)

        brain.complete.assert_not_awaited()

    def test_agent_request_accepts_doom(self):
        request = AgentRequest(
            agent_id="doom",
            text="Review my code",
            session_id="test_session",
        )

        self.assertEqual(request.agent_id, "doom")

    def test_agent_request_rejects_unknown_agent(self):
        with self.assertRaises(ValidationError):
            AgentRequest(
                agent_id="unknown",
                text="Hello",
                session_id="test_session",
            )


if __name__ == "__main__":
    unittest.main()
