import sys
import types
import unittest
from unittest import mock

from Modules.actions import add_action_units, ask_model, build_data, decide_actions


def sensors_ok():
    return {"watered": True, "temperature": 22, "humidity": 50, "light": 60}


class ActionsTests(unittest.TestCase):
    def test_numbers_get_units(self):
        answer = {
            "irrigation": False,
            "temperature": 22,
            "humidity": 55,
            "light": 65,
            "replace": False,
            "nutrients": True,
        }
        actions = add_action_units(answer)
        self.assertEqual(actions["temperature"], "22°C")
        self.assertEqual(actions["humidity"], "55%")
        self.assertEqual(actions["light"], "65%")

    def test_no_numbers_no_units(self):
        answer = {"irrigation": True, "replace": False, "nutrients": False}
        actions = add_action_units(answer)
        self.assertEqual(actions, {"irrigation": True, "replace": False, "nutrients": False})

    def test_data_says_what_is_ok(self):
        sensors = {"watered": False, "temperature": 30, "humidity": 50, "light": 60}
        prompt = build_data(sensors, "healthy", "Soybean (Glycine max)")
        self.assertIn("Temperature: 30°C, too high", prompt)
        self.assertIn("Humidity: 50%, OK", prompt)
        self.assertIn("Watered: no", prompt)
        self.assertIn("Plant: Soybean (Glycine max)", prompt)

    def test_model_failure_gives_error_and_no_actions(self):
        with mock.patch("Modules.actions.ask_model", side_effect=RuntimeError("boom")):
            actions, summary, raw, error = decide_actions("model.gguf", sensors_ok(), "healthy", "Soybean (Glycine max)")
        self.assertIsNone(actions)
        self.assertIsNone(summary)
        self.assertIsNone(raw)
        self.assertEqual(error, "boom")

    def test_model_answer_is_used_as_it_is(self):
        answer = {"irrigation": True, "temperature": 22, "replace": False, "nutrients": True}
        with mock.patch("Modules.actions.ask_model", return_value=("Some text.", answer, {})):
            actions, summary, raw, error = decide_actions("model.gguf", sensors_ok(), "healthy", "Soybean (Glycine max)")
        self.assertEqual(actions["irrigation"], True)
        self.assertEqual(actions["temperature"], "22°C")
        self.assertEqual(actions["nutrients"], True)
        self.assertEqual(summary, "Some text.")
        self.assertIsNone(error)

    def test_model_gives_summary_then_json(self):
        calls = []

        class FakeLlama:
            def __init__(self, **kwargs):
                pass

            def create_completion(self, **kwargs):
                calls.append(kwargs)
                if len(calls) == 1:
                    return {"choices": [{"text": "All fine."}]}
                text = '{"irrigation": true, "replace": false, "nutrients": false}'
                return {"choices": [{"text": text}]}

        fake_module = types.SimpleNamespace(Llama=FakeLlama)
        with mock.patch.dict(sys.modules, {"llama_cpp": fake_module}):
            summary, answer, raw = ask_model("model.gguf", sensors_ok(), "healthy", "Soybean (Glycine max)")

        self.assertEqual(summary, "All fine.")
        self.assertTrue(answer["irrigation"])
        self.assertTrue(calls[1]["prompt"].endswith("All fine.\n"))


if __name__ == "__main__":
    unittest.main()
