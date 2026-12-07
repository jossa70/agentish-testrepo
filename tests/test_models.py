import unittest
from datetime import date

from todo.models import parse_due_date


class ParseDueDateTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_due_date("2026-12-24"), date(2026, 12, 24))

    def test_invalid(self):
        for text in ["2026-13-01", "2026-02-30", "20261224", "2026-1-5", "imorgon"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError) as ctx:
                    parse_due_date(text)
                self.assertIn("Ogiltigt datum", str(ctx.exception))
                self.assertIn(text, str(ctx.exception))
