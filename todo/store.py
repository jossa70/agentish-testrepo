"""Lagrar uppgifterna i en JSON-fil."""
import json
from datetime import date
from pathlib import Path

from todo.models import Task


class TaskNotFound(Exception):
    def __init__(self, task_id: int):
        super().__init__(f"Uppgift {task_id} finns inte")
        self.task_id = task_id


class TaskStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self) -> list[Task]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [Task.from_dict(item) for item in data]

    def save(self, tasks: list[Task]) -> None:
        self.path.write_text(
            json.dumps([t.to_dict() for t in tasks], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add(self, title: str, due: date | None = None) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("Titeln får inte vara tom")
        tasks = self.load()
        task = Task(id=max((t.id for t in tasks), default=0) + 1, title=title, due=due)
        tasks.append(task)
        self.save(tasks)
        return task

    def complete(self, task_id: int) -> Task:
        tasks = self.load()
        task = self._find(tasks, task_id)
        task.done = True
        self.save(tasks)
        return task

    def reopen(self, task_id: int) -> Task:
        tasks = self.load()
        task = self._find(tasks, task_id)
        task.done = False
        self.save(tasks)
        return task

    def set_due(self, task_id: int, due: date | None) -> Task:
        tasks = self.load()
        task = self._find(tasks, task_id)
        task.due = due
        self.save(tasks)
        return task

    def overdue(self, today: date) -> list[Task]:
        return [t for t in self.load() if t.due is not None and t.due < today and not t.done]

    def remove(self, task_id: int) -> Task:
        tasks = self.load()
        task = self._find(tasks, task_id)
        tasks.remove(task)
        self.save(tasks)
        return task

    @staticmethod
    def _find(tasks: list[Task], task_id: int) -> Task:
        for task in tasks:
            if task.id == task_id:
                return task
        raise TaskNotFound(task_id)
