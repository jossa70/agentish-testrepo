"""Kommandoradsgränssnittet: python -m todo <kommando>."""
import argparse
import os
import sys
from datetime import date
from pathlib import Path

from todo.models import is_overdue, parse_due_date
from todo.store import TaskNotFound, TaskStore

DEFAULT_FILE = "todo.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="todo", description="En liten att göra-lista")
    parser.add_argument("--file", help=f"JSON-fil (standard: $TODO_FILE eller {DEFAULT_FILE})")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Lägg till en uppgift")
    add.add_argument("title")
    add.add_argument("--due", metavar="ÅÅÅÅ-MM-DD", help="Förfallodatum")

    lst = sub.add_parser("list", help="Lista uppgifter")
    lst.add_argument("--all", action="store_true", help="Visa även klara uppgifter")
    lst.add_argument("--overdue", action="store_true", help="Visa bara försenade uppgifter")
    lst.add_argument("--due-before", metavar="ÅÅÅÅ-MM-DD",
                     help="Visa bara uppgifter med förfallodatum före datumet")

    done = sub.add_parser("done", help="Markera en uppgift som klar")
    done.add_argument("id", type=int)

    undone = sub.add_parser("undone", help="Öppna en klar uppgift igen")
    undone.add_argument("id", type=int)

    due = sub.add_parser("due", help="Sätt eller ta bort förfallodatum")
    due.add_argument("id", type=int)
    due.add_argument("date", nargs="?", metavar="datum", help="ÅÅÅÅ-MM-DD")
    due.add_argument("--clear", action="store_true", help="Ta bort förfallodatumet")

    rm = sub.add_parser("remove", help="Ta bort en uppgift")
    rm.add_argument("id", type=int)
    return parser


def format_task(task, today: date) -> str:
    mark = "x" if task.done else " "
    line = f"[{mark}] {task.id}: {task.title}"
    if task.due is not None:
        flag = ", FÖRSENAD" if is_overdue(task, today) else ""
        line += f" (förfaller {task.due.isoformat()}{flag})"
    return line


def sort_tasks(tasks: list) -> list:
    """Öppna uppgifter efter förfallodatum (utan datum sist) och id, därefter klara i id-ordning."""
    open_tasks = sorted(
        (t for t in tasks if not t.done),
        key=lambda t: (t.due is None, t.due or date.min, t.id),
    )
    done_tasks = sorted((t for t in tasks if t.done), key=lambda t: t.id)
    return open_tasks + done_tasks


def main(argv: list[str] | None = None, out=sys.stdout, err=sys.stderr,
         today: date | None = None) -> int:
    today = today or date.today()
    args = build_parser().parse_args(argv)
    store = TaskStore(Path(args.file or os.environ.get("TODO_FILE", DEFAULT_FILE)))
    try:
        if args.command == "add":
            due = parse_due_date(args.due) if args.due is not None else None
            task = store.add(args.title, due)
            suffix = f" (förfaller {due.isoformat()})" if due else ""
            print(f"La till {task.id}: {task.title}{suffix}", file=out)
        elif args.command == "list":
            tasks = [t for t in store.load() if args.all or not t.done]
            if args.overdue:
                tasks = [t for t in tasks if is_overdue(t, today)]
            if args.due_before is not None:
                limit = parse_due_date(args.due_before)
                tasks = [t for t in tasks if t.due is not None and t.due < limit]
            tasks = sort_tasks(tasks)
            if not tasks:
                print("Inga uppgifter", file=out)
            for task in tasks:
                print(format_task(task, today), file=out)
        elif args.command == "done":
            task = store.complete(args.id)
            print(f"Klar: {task.id}: {task.title}", file=out)
        elif args.command == "undone":
            task = store.reopen(args.id)
            print(f"Öppnad igen: {task.id}: {task.title}", file=out)
        elif args.command == "due":
            if (args.date is None) == (not args.clear):
                raise ValueError("Ange antingen ett datum eller --clear")
            due = None if args.clear else parse_due_date(args.date)
            task = store.set_due(args.id, due)
            if due is None:
                print(f"Inget förfallodatum {task.id}: {task.title}", file=out)
            else:
                print(f"Förfaller {task.id}: {task.title} {due.isoformat()}", file=out)
        elif args.command == "remove":
            task = store.remove(args.id)
            print(f"Tog bort {task.id}: {task.title}", file=out)
    except (TaskNotFound, ValueError) as e:
        print(f"Fel: {e}", file=err)
        return 1
    return 0
