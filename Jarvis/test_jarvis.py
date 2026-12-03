import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from Jarvis import JARVIS


class AssistantReplyTests(unittest.TestCase):
    def test_each_turn_receives_previous_conversation(self):
        class Message:
            def __init__(self, content):
                self.content = content

        class Agent:
            def __init__(self):
                self.calls = []

            def invoke(self, payload):
                self.calls.append(payload["messages"])
                return {
                    "messages": payload["messages"]
                    + [Message(f"reply {len(self.calls)}")]
                }

        agent = Agent()
        messages, first_reply = JARVIS.assistant_reply(agent, [], "hello")
        next_messages, second_reply = JARVIS.assistant_reply(
            agent, messages, "follow up"
        )

        self.assertEqual(first_reply, "reply 1")
        self.assertEqual(second_reply, "reply 2")
        self.assertEqual(agent.calls[1][0], ("user", "hello"))
        self.assertEqual(agent.calls[1][1].content, "reply 1")
        self.assertEqual(next_messages[-1].content, "reply 2")


class LocalTaskTests(unittest.TestCase):
    def test_tasks_can_be_added_listed_and_completed(self):
        with tempfile.TemporaryDirectory() as directory:
            task_file = Path(directory) / "tasks.json"
            with patch.object(JARVIS, "TASKS_FILE", str(task_file)):
                added = JARVIS.manage_daily_tasks.invoke(
                    {"action": "add", "content": "Check the mail"}
                )
                task_id = added.split(":", 1)[0].split()[-1]

                self.assertIn(task_id, JARVIS.manage_daily_tasks.invoke({"action": "list"}))
                completed = JARVIS.manage_daily_tasks.invoke(
                    {"action": "complete", "task_id": task_id}
                )
                self.assertIn("Completed task", completed)
                self.assertIn("[x]", JARVIS.manage_daily_tasks.invoke({"action": "list"}))

    def test_malformed_task_data_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            task_file = Path(directory) / "tasks.json"
            task_file.write_text('[{"id": 7}]', encoding="utf-8")
            with patch.object(JARVIS, "TASKS_FILE", str(task_file)):
                with self.assertRaises(ValueError):
                    JARVIS.manage_daily_tasks.invoke({"action": "list"})


if __name__ == "__main__":
    unittest.main()
