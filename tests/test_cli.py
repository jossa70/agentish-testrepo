import io
import tempfile
import unittest
from pathlib import Path

from todo.cli import main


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
