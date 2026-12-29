import unittest

from sldg_assistant import MAX_CONTEXT_MESSAGES, build_copilot_prompt


class CopilotAssistantTests(unittest.TestCase):
    def test_prompt_keeps_recent_chat_roles_and_content(self):
        messages = [
            {"role": "user", "content": "I am exploring design."},
            {"role": "assistant", "content": "Try a small portfolio project."},
            {"role": "user", "content": "What should I practise next?"},
        ]

        prompt = build_copilot_prompt(messages)

        self.assertIn("Student: I am exploring design.", prompt)
        self.assertIn("Copilot: Try a small portfolio project.", prompt)
        self.assertIn("Student: What should I practise next?", prompt)

    def test_prompt_limits_context_to_the_most_recent_messages(self):
        messages = [
            {"role": "user", "content": f"Message {index}"}
            for index in range(MAX_CONTEXT_MESSAGES + 2)
        ]

        prompt = build_copilot_prompt(messages)

        self.assertNotIn("\nStudent: Message 0\n", prompt)
        self.assertNotIn("\nStudent: Message 1\n", prompt)
        self.assertIn(f"Message {MAX_CONTEXT_MESSAGES + 1}", prompt)


if __name__ == "__main__":
    unittest.main()
