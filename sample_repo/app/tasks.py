"""A small to-do list kept in memory. Long enough to need more than one chunk."""

from dataclasses import dataclass


@dataclass
class Task:
    title: str
    owner: str
    done: bool = False


class TaskList:
    def __init__(self):
        self._tasks = []

    def add(self, title, owner):
        """Add a task. A title cannot be blank."""
        if not title.strip():
            raise ValueError("A task needs a title.")
        task = Task(title.strip(), owner)
        self._tasks.append(task)
        return task

    def complete(self, title):
        """Mark the first task with this title as done."""
        for task in self._tasks:
            if task.title == title and not task.done:
                task.done = True
                return task
        raise KeyError(title)

    def pending(self, owner=None):
        """Return unfinished tasks, for one owner or for everyone."""
        return [
            task for task in self._tasks
            if not task.done and (owner is None or task.owner == owner)
        ]

    def summary(self):
        """Count finished and unfinished tasks."""
        done = sum(1 for task in self._tasks if task.done)
        return {"done": done, "pending": len(self._tasks) - done}


def format_task(task):
    """Show a task as one line of text."""
    mark = "x" if task.done else " "
    return f"[{mark}] {task.title} ({task.owner})"
