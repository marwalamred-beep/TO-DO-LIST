
"""Task CRUD, filtering, sorting, and JSON persistence for My Tasks."""
from __future__ import annotations

import json
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Iterable

DATABASE_PATH = Path(__file__).with_name("tasks.json")
CATEGORIES = ["Work", "Study", "Personal", "Health", "Shopping", "Other"]
PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["Pending", "In Progress", "Completed"]


class TaskDatabaseError(Exception):
    """Raised when the task database cannot be loaded or saved."""


def load_tasks(database_path: str | Path = DATABASE_PATH) -> list[dict[str, Any]]:
    """Load tasks; create an empty JSON database when it does not exist."""
    path = Path(database_path)
    if not path.exists():
        save_tasks([], path)
        return []
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        # Preserve the damaged file for recovery rather than silently overwriting it.
        raise TaskDatabaseError(
            f"{path.name} contains invalid JSON. Fix or restore the file before continuing."
        ) from exc
    except OSError as exc:
        raise TaskDatabaseError(f"Could not read {path.name}: {exc}") from exc

    if not isinstance(data, list):
        raise TaskDatabaseError(f"{path.name} must contain a JSON list.")
    for index, task in enumerate(data):
        if not isinstance(task, dict) or not all(
            key in task for key in ("id", "title", "category", "priority", "status")
        ):
            raise TaskDatabaseError(f"Invalid task record at position {index + 1}.")
    return data


def save_tasks(tasks: list[dict[str, Any]], database_path: str | Path = DATABASE_PATH) -> None:
    """Write tasks atomically to JSON to reduce the risk of partial files."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(tasks, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)
    except OSError as exc:
        raise TaskDatabaseError(f"Could not save {path.name}: {exc}") from exc


def add_task(
    title: str,
    description: str = "",
    category: str = "Personal",
    priority: str = "Medium",
    due_date: str | None = None,
    status: str = "Pending",
    database_path: str | Path = DATABASE_PATH,
) -> dict[str, Any]:
    """Create, persist, and return a task."""
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Task title cannot be empty.")
    if category not in CATEGORIES or priority not in PRIORITIES or status not in STATUSES:
        raise ValueError("Invalid category, priority, or status.")
    if due_date:
        date.fromisoformat(due_date)

    tasks = load_tasks(database_path)
    task = {
        "id": str(uuid.uuid4()),
        "title": clean_title,
        "description": description.strip(),
        "category": category,
        "priority": priority,
        "due_date": due_date,
        "status": status,
        "created_at": date.today().isoformat(),
    }
    tasks.append(task)
    save_tasks(tasks, database_path)
    return task


def update_task(
    task_id: str,
    updates: dict[str, Any],
    database_path: str | Path = DATABASE_PATH,
) -> dict[str, Any]:
    """Update allowed task fields and persist the result."""
    allowed = {"title", "description", "category", "priority", "due_date", "status"}
    if not set(updates).issubset(allowed):
        raise ValueError("Updates contain unsupported task fields.")
    tasks = load_tasks(database_path)
    for task in tasks:
        if task["id"] == task_id:
            if "title" in updates and not str(updates["title"]).strip():
                raise ValueError("Task title cannot be empty.")
            if "category" in updates and updates["category"] not in CATEGORIES:
                raise ValueError("Invalid category.")
            if "priority" in updates and updates["priority"] not in PRIORITIES:
                raise ValueError("Invalid priority.")
            if "status" in updates and updates["status"] not in STATUSES:
                raise ValueError("Invalid status.")
            if updates.get("due_date"):
                date.fromisoformat(updates["due_date"])
            task.update(updates)
            save_tasks(tasks, database_path)
            return task
    raise KeyError(f"Task not found: {task_id}")


def delete_task(task_id: str, database_path: str | Path = DATABASE_PATH) -> bool:
    """Delete a task by its unique ID."""
    tasks = load_tasks(database_path)
    remaining = [task for task in tasks if task["id"] != task_id]
    if len(remaining) == len(tasks):
        return False
    save_tasks(remaining, database_path)
    return True


def complete_task(task_id: str, database_path: str | Path = DATABASE_PATH) -> dict[str, Any]:
    """Mark a task as completed."""
    return update_task(task_id, {"status": "Completed"}, database_path)


def filter_tasks(
    tasks: Iterable[dict[str, Any]],
    view: str = "All Tasks",
    search: str = "",
    category: str = "All",
    priority: str = "All",
    status: str = "All",
    today: str | None = None,
) -> list[dict[str, Any]]:
    """Apply dashboard view and user-selected filters."""
    today = today or date.today().isoformat()
    result = list(tasks)
    if view == "Today's Tasks":
        result = [t for t in result if t.get("due_date") == today and t["status"] != "Completed"]
    elif view == "Upcoming Tasks":
        result = [t for t in result if t.get("due_date") and t["due_date"] > today and t["status"] != "Completed"]
    elif view == "Completed Tasks":
        result = [t for t in result if t["status"] == "Completed"]
    elif view == "Pending Tasks":
        result = [t for t in result if t["status"] == "Pending"]

    if search.strip():
        needle = search.casefold().strip()
        result = [t for t in result if needle in t["title"].casefold()]
    if category != "All":
        result = [t for t in result if t["category"] == category]
    if priority != "All":
        result = [t for t in result if t["priority"] == priority]
    if status != "All":
        result = [t for t in result if t["status"] == status]
    return result


def sort_tasks(tasks: Iterable[dict[str, Any]], sort_by: str = "Due date") -> list[dict[str, Any]]:
    """Sort tasks by due date, priority, or creation date."""
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    if sort_by == "Priority":
        return sorted(tasks, key=lambda t: (priority_order.get(t["priority"], 3), t.get("due_date") or "9999-12-31"))
    if sort_by == "Creation date":
        return sorted(tasks, key=lambda t: t.get("created_at", ""), reverse=True)
    return sorted(tasks, key=lambda t: t.get("due_date") or "9999-12-31")


def get_stats(tasks: Iterable[dict[str, Any]]) -> dict[str, int | float]:
    """Calculate dashboard task counts and completion percentage."""
    tasks = list(tasks)
    total = len(tasks)
    completed = sum(t["status"] == "Completed" for t in tasks)
    pending = sum(t["status"] == "Pending" for t in tasks)
    in_progress = sum(t["status"] == "In Progress" for t in tasks)
    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "in_progress": in_progress,
        "progress": (completed / total * 100) if total else 0.0,
    }
