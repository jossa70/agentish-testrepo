import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from todo.store import TaskNotFound, TaskStore


class TaskStoreTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.store = TaskStore(Path(self.dir.name) / "todo.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_empty_when_file_missing(self):
        self.assertEqual(self.store.load(), [])

    def test_add_assigns_increasing_ids(self):
        self.assertEqual(self.store.add("Handla").id, 1)
        self.assertEqual(self.store.add("Diska").id, 2)
        self.assertEqual([t.title for t in self.store.load()], ["Handla", "Diska"])

    def test_add_rejects_blank_title(self):
        with self.assertRaises(ValueError):
            self.store.add("   ")

    def test_complete_marks_task_done(self):
        self.store.add("Handla")
        self.store.complete(1)
        self.assertTrue(self.store.load()[0].done)

    def test_reopen_marks_done_task_open_and_persists(self):
        self.store.add("Handla")
        self.store.complete(1)
        task = self.store.reopen(1)
        self.assertFalse(task.done)
        self.assertFalse(TaskStore(self.store.path).load()[0].done)

    def test_reopen_open_task_stays_open(self):
        self.store.add("Handla")
        self.assertFalse(self.store.reopen(1).done)

    def test_reopen_unknown_id_raises(self):
        with self.assertRaises(TaskNotFound):
            self.store.reopen(99)

    def test_remove_deletes_task(self):
        self.store.add("Handla")
        self.store.remove(1)
        self.assertEqual(self.store.load(), [])

    def test_unknown_id_raises(self):
        with self.assertRaises(TaskNotFound):
            self.store.complete(42)

    def test_load_without_due_key(self):
        self.store.path.write_text(
            json.dumps([{"id": 1, "title": "Handla", "done": False}]), encoding="utf-8"
        )
        tasks = self.store.load()
        self.assertEqual(len(tasks), 1)
        self.assertEqual((tasks[0].id, tasks[0].title), (1, "Handla"))
        self.assertIsNone(tasks[0].due)

    def test_add_with_due_persists(self):
        self.store.add("Handla", due=date(2026, 12, 24))
        self.assertEqual(self.store.load()[0].due, date(2026, 12, 24))
        self.assertIn("2026-12-24", self.store.path.read_text(encoding="utf-8"))

    def test_set_due_changes_and_clears(self):
        self.store.add("Handla")
        self.store.set_due(1, date(2026, 1, 5))
        self.assertEqual(self.store.load()[0].due, date(2026, 1, 5))
        self.store.set_due(1, None)
        self.assertIsNone(self.store.load()[0].due)

    def test_set_due_unknown_id(self):
        with self.assertRaises(TaskNotFound):
            self.store.set_due(42, date(2026, 1, 5))

    def test_overdue_returns_only_past_due(self):
        self.store.add("A", due=date(2026, 1, 5))
        self.store.add("B", due=date(2026, 2, 1))
        self.store.add("C")
        self.assertEqual([t.id for t in self.store.overdue(date(2026, 1, 10))], [1])

    def test_overdue_excludes_done_and_today(self):
        self.store.add("A", due=date(2026, 1, 5))
        self.store.add("B", due=date(2026, 1, 10))
        self.store.complete(1)
        self.assertEqual(self.store.overdue(date(2026, 1, 10)), [])
