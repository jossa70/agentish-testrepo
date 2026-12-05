import tempfile
import unittest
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
