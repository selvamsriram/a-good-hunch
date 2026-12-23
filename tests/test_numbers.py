"""The three definitions of a number (Section 2.5)."""
import unittest

from hunch.numbers_in_text import all_numbers, answer_numbers, distinctive, identifier_numbers, loose_numbers, question_numbers, strict_numbers


class Numbers(unittest.TestCase):
    def test_one_spelling_per_value(self):
        self.assertEqual(strict_numbers("$98,900 of income"), {"98900"})
        self.assertEqual(strict_numbers("make $180k"), {"180000"})
        self.assertEqual(all_numbers("a fee of 1,250.50 yen"), {"1250.50"})

    def test_strict_drops_what_is_not_a_quantity(self):
        self.assertEqual(strict_numbers("Form 8949 and Section 121 before April 15, 2026"), set())
        self.assertEqual(strict_numbers("1099-K threshold 2026 IRS $20,000"), {"20000"})
        self.assertEqual(strict_numbers("401(k) catch-up 2026"), set())
        self.assertEqual(strict_numbers("call 800-829-1040"), set())

    def test_definitions_are_nested(self):
        q = "IRS 2026 RMD divisor 26.5 age 73 Form 5329 25% penalty"
        self.assertLessEqual(strict_numbers(q), loose_numbers(q))
        self.assertEqual(strict_numbers(q), {"26.5", "73", "25"})
        self.assertEqual(distinctive(strict_numbers(q)), {"26.5"})

    def test_a_number_is_not_found_inside_another(self):
        self.assertNotIn("24", all_numbers("24,480 or 3.24"))

    def test_the_users_numbers_in_any_form(self):
        self.assertLessEqual({"2", "12", "401", "180000"}, question_numbers("two 12 oz cups, a 401k and $180k"))

    def test_identifiers(self):
        self.assertEqual(identifier_numbers("IRS Form 8843 and 1040-NR"), {"8843", "1040"})

    def test_answers_are_read_without_citation_marks(self):
        self.assertEqual(answer_numbers("The limit is 200 mg a day.[[cite:S01]] A cup has about 155 mg."), {"200", "155"})


if __name__ == "__main__":
    unittest.main()
