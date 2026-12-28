import unittest

from agent.qa_agent import valid
from app.claims_api import adjudicate


class GuardrailTests(unittest.TestCase):
    def test_rejects_bad_model_output(self):
        self.assertFalse(valid({"id": "x", "code": 500}))
        self.assertFalse(valid("not a case"))

    def test_boolean_is_not_an_amount(self):
        self.assertEqual(adjudicate({"amount": True})[0], 400)


if __name__ == "__main__":
    unittest.main()
