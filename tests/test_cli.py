import io
import json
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

    def run_cli(self, *args, today=date(2026, 12, 1)):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--file", self.file, *args], out=out, err=err, today=today)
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

    def write(self, *tasks):
        with open(self.file, "w", encoding="utf-8") as f:
            json.dump(list(tasks), f)

    def test_due_shown(self):  # AC1
        self.write({"id": 1, "title": "Handla", "done": False, "due": "2026-12-24"})
        self.assertEqual(self.run_cli("list")[1], "[ ] 1: Handla (förfaller 2026-12-24)\n")

    def test_overdue_flagged(self):  # AC2
        self.write({"id": 1, "title": "Handla", "done": False, "due": "2026-12-24"})
        out = self.run_cli("list", today=date(2026, 12, 25))[1]
        self.assertEqual(out, "[ ] 1: Handla (förfaller 2026-12-24, FÖRSENAD)\n")

    def test_done_not_overdue(self):  # AC3
        self.write({"id": 1, "title": "Handla", "done": True, "due": "2026-12-24"})
        out = self.run_cli("list", "--all", today=date(2026, 12, 25))[1]
        self.assertEqual(out, "[x] 1: Handla (förfaller 2026-12-24)\n")

    def test_due_today_not_overdue(self):  # AC4
        self.write({"id": 1, "title": "Handla", "done": False, "due": "2026-12-24"})
        out = self.run_cli("list", today=date(2026, 12, 24))[1]
        self.assertNotIn("FÖRSENAD", out)

    def test_sort_open_by_due(self):  # AC5
        self.write(
            {"id": 1, "title": "a", "done": False, "due": None},
            {"id": 2, "title": "b", "done": False, "due": "2026-03-01"},
            {"id": 3, "title": "c", "done": False, "due": "2026-01-15"},
            {"id": 4, "title": "d", "done": False, "due": None},
        )
        lines = self.run_cli("list")[1].splitlines()
        self.assertEqual([l.split(":")[0] for l in lines], ["[ ] 3", "[ ] 2", "[ ] 1", "[ ] 4"])

    def test_done_after_open_with_all(self):  # AC6
        self.write(
            {"id": 1, "title": "a", "done": True, "due": "2026-01-01"},
            {"id": 2, "title": "b", "done": False, "due": None},
        )
        lines = self.run_cli("list", "--all")[1].splitlines()
        self.assertTrue(lines[0].startswith("[ ] 2"))
        self.assertTrue(lines[1].startswith("[x] 1"))

    def test_old_format_without_due(self):  # AC7
        self.write({"id": 1, "title": "Handla", "done": False})
        code, out, _ = self.run_cli("list")
        self.assertEqual((code, out), (0, "[ ] 1: Handla\n"))

    def seed_filter(self):
        self.write(
            {"id": 1, "title": "a", "done": False, "due": "2026-06-01"},
            {"id": 2, "title": "b", "done": False, "due": "2026-06-20"},
            {"id": 3, "title": "c", "done": False},
            {"id": 4, "title": "d", "done": True, "due": "2026-05-01"},
        )

    def filter_ids(self, *args):
        code, out, _ = self.run_cli("list", *args, today=date(2026, 6, 10))
        self.assertEqual(code, 0)
        return [line.split(":")[0] for line in out.splitlines()]

    def test_filter_overdue(self):  # AC1
        self.seed_filter()
        self.assertEqual(self.filter_ids("--overdue"), ["[ ] 1"])

    def test_filter_due_before_strict(self):  # AC2
        self.seed_filter()
        self.assertEqual(self.filter_ids("--due-before", "2026-06-20"), ["[ ] 1"])

    def test_filter_due_before_with_all(self):  # AC3
        self.seed_filter()
        self.assertEqual(
            self.filter_ids("--all", "--due-before", "2026-06-20"), ["[ ] 1", "[x] 4"])

    def test_filter_overdue_none_matches(self):  # AC4
        self.write({"id": 1, "title": "a", "done": False})
        code, out, _ = self.run_cli("list", "--overdue", today=date(2026, 6, 10))
        self.assertEqual((code, out), (0, "Inga uppgifter\n"))

    def test_filter_due_before_invalid_date(self):  # AC5
        code, _, err = self.run_cli("list", "--due-before", "2026-02-30")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("Fel: Ogiltigt datum: 2026-02-30"))

    def test_filter_combined(self):  # AC6
        self.write(
            {"id": 1, "title": "a", "done": False, "due": "2026-06-01"},
            {"id": 2, "title": "b", "done": False, "due": "2026-05-01"},
        )
        self.assertEqual(self.filter_ids("--overdue", "--due-before", "2026-05-15"), ["[ ] 2"])
