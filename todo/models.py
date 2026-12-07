"""Datamodellen för en uppgift."""
import re
from dataclasses import dataclass
from datetime import date

_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def parse_due_date(text: str) -> date:
    """Tolkar ett datum på formatet ÅÅÅÅ-MM-DD."""
    if _DATE_RE.fullmatch(text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            pass
    raise ValueError(f"Ogiltigt datum: {text} (förväntade ÅÅÅÅ-MM-DD)")


@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    due: date | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "done": self.done,
            "due": self.due.isoformat() if self.due else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        due = data.get("due")
        return cls(
            id=data["id"],
            title=data["title"],
            done=data.get("done", False),
            due=date.fromisoformat(due) if due else None,
        )


def is_overdue(task: Task, today: date) -> bool:
    """En uppgift är försenad när förfallodatumet passerat och den inte är klar."""
    return task.due is not None and task.due < today and not task.done
