import unittest

from src.progression_rules import (
    apply_locked_directives_to_plan,
    build_progression_directives,
    format_directives_for_prompt,
    _parse_rir,
)


class ProgressionRulesTests(unittest.TestCase):
    def test_high_rir_is_contextual_review_even_when_described_as_easy(self):
        rows = {"Thursday": [{"exercise": "Cable fly", "reps": "15", "load": "10", "log": "10 kg x 15/15/15 @ 6 RIR, easy"}]}
        directive = build_progression_directives(rows)[0]
        self.assertEqual((directive["signal"], directive["parsed_rir"]), ("review", 6))
        prompt = format_directives_for_prompt([directive])
        self.assertIn("Never assume missing later-session results", prompt)
        self.assertIn("do not infer per-set RIR", prompt)

    def test_rir_review_applies_across_week(self):
        for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
            with self.subTest(day=day):
                result = build_progression_directives({day: [{"exercise": "Curl", "log": "12 x 12 @ 5 RIR"}]})
                self.assertEqual(result[0]["reason"], "high_rir")

    def test_easy_with_pain_does_not_progress(self):
        result = build_progression_directives({"Thursday": [{"exercise": "Fly", "log": "easy at 6 RIR but shoulder pain"}]})
        self.assertNotEqual(result[0]["signal"], "progress")

    def test_high_effort_does_not_progress(self):
        result = build_progression_directives({"Monday": [{"exercise": "Bench", "log": "70 kg x 8 @ 1 RIR"}]})
        self.assertEqual(result[0]["reason"], "low_rir")

    def test_ambiguous_and_invalid_rir_are_not_guessed(self):
        self.assertIsNone(_parse_rir("set 1: 5 RIR; set 2: 3 RIR"))
        self.assertIsNone(_parse_rir("12 RIR"))
        self.assertEqual(_parse_rir("RIR: 5"), 5)

    def test_build_directives_marks_keep_signal_as_hold_lock(self):
        prior_supplemental = {
            "Tuesday": [
                {
                    "exercise": "Reverse Pec Deck",
                    "reps": "18",
                    "load": "42.5",
                    "log": "Done, keep this weight and reps next week",
                }
            ],
            "Thursday": [],
            "Saturday": [],
        }

        directives = build_progression_directives(prior_supplemental)
        self.assertEqual(len(directives), 1)
        directive = directives[0]
        self.assertTrue(directive["hold_lock"])
        self.assertEqual(directive["target_reps"], 18)
        self.assertEqual(directive["target_load"], 42.5)

    def test_apply_locked_directive_updates_prescription_line(self):
        plan = """## TUESDAY
### B2. Reverse Pec Deck
- 4 x 18 @ 42 kg
- **Rest:** 60 seconds
- **Notes:** Hold here.
"""
        directives = [
            {
                "day_name": "tuesday",
                "exercise_name": "Reverse Pec Deck",
                "hold_lock": True,
                "target_reps": 18,
                "target_load": 42.5,
            }
        ]

        updated, applied = apply_locked_directives_to_plan(plan, directives)
        self.assertEqual(applied, 1)
        self.assertIn("- 4 x 18 @ 42.5 kg", updated)


if __name__ == "__main__":
    unittest.main()

