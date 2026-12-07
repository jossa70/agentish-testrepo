import io
import tempfile
import unittest
from datetime import date
from pathlib import Path

from todo.cli import main
from todo.store import TaskStore


class CliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.file = str(Path(self.dir.name) / "todo.json")

    def tearDown(self):
        self.dir.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--file", self.file, *args], out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def test_add_and_list(self):
        self.run_cli("add", "Handla")
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(out, "[ ] 1: Handla\n")

    def test_list_hides_done_unless_all(self):
        self.run_cli("add", "Handla")
        self.run_cli("done", "1")
        self.assertEqual(self.run_cli("list")[1], "Inga uppgifter\n")
        self.assertEqual(self.run_cli("list", "--all")[1], "[x] 1: Handla\n")

    def test_undone_reopens_task(self):
        self.run_cli("add", "Handla mjölk")
        self.run_cli("done", "1")
        code, out, _ = self.run_cli("undone", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out, "Öppnad igen: 1: Handla mjölk\n")
        self.assertEqual(self.run_cli("list")[1], "[ ] 1: Handla mjölk\n")

    def test_undone_unknown_id_gives_error(self):
        code, _, err = self.run_cli("undone", "99")
        self.assertEqual(code, 1)
        self.assertEqual(err, "Fel: Uppgift 99 finns inte\n")

    def test_unknown_id_gives_error(self):
        code, _, err = self.run_cli("done", "7")
        self.assertEqual(code, 1)
        self.assertIn("Uppgift 7 finns inte", err)

    def _due_of(self, task_id=1):
        return [t for t in TaskStore(Path(self.file)).load() if t.id == task_id][0].due

    def test_add_with_due(self):
        code, out, _ = self.run_cli("add", "Handla", "--due", "2026-12-24")
        self.assertEqual(code, 0)
        self.assertEqual(out, "La till 1: Handla (förfaller 2026-12-24)\n")
        self.assertEqual(self._due_of(), date(2026, 12, 24))

    def test_add_with_invalid_due(self):
        code, _, err = self.run_cli("add", "Handla", "--due", "2026-13-01")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("Fel: Ogiltigt datum: 2026-13-01"))
        self.assertEqual(TaskStore(Path(self.file)).load(), [])

    def test_due_sets_date(self):
        self.run_cli("add", "Handla")
        code, out, _ = self.run_cli("due", "1", "2026-06-01")
        self.assertEqual(code, 0)
        self.assertEqual(out, "Förfaller 1: Handla 2026-06-01\n")
        self.assertEqual(self._due_of(), date(2026, 6, 1))

    def test_due_clear(self):
        self.run_cli("add", "Handla", "--due", "2026-06-01")
        code, out, _ = self.run_cli("due", "1", "--clear")
        self.assertEqual(code, 0)
        self.assertEqual(out, "Inget förfallodatum 1: Handla\n")
        self.assertIsNone(self._due_of())

    def test_due_invalid_date_keeps_old(self):
        self.run_cli("add", "Handla", "--due", "2026-06-01")
        code, _, err = self.run_cli("due", "1", "31/12")
        self.assertEqual(code, 1)
        self.assertIn("Ogiltigt datum", err)
        self.assertEqual(self._due_of(), date(2026, 6, 1))

    def test_due_unknown_id(self):
        code, _, err = self.run_cli("due", "7", "2026-06-01")
        self.assertEqual(code, 1)
        self.assertIn("Uppgift 7 finns inte", err)

    def test_due_needs_date_or_clear(self):
        self.run_cli("add", "Handla")
        code, _, err = self.run_cli("due", "1")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("Fel:"))

    def test_due_rejects_both_date_and_clear(self):
        self.run_cli("add", "Handla")
        code, _, err = self.run_cli("due", "1", "2026-06-01", "--clear")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("Fel:"))
        self.assertIsNone(self._due_of())
