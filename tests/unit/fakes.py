"""In-memory test double for the ``TodoRepository`` port."""

from dataclasses import replace

from pytodo.domain.todo import Todo


class InMemoryTodoRepository:
    """Dict-backed repository that stores copies, like a real database would."""

    def __init__(self) -> None:
        self._items: dict[int, Todo] = {}
        self._next_id = 1

    def add(self, todo: Todo) -> Todo:
        stored = replace(todo, id=self._next_id)
        self._next_id += 1
        self._items[stored.id] = stored
        return replace(stored)

    def get(self, todo_id: int) -> Todo | None:
        item = self._items.get(todo_id)
        return replace(item) if item else None

    def list(self) -> list[Todo]:
        items = sorted(self._items.values(), key=lambda t: (t.created_at, t.id), reverse=True)
        return [replace(t) for t in items]

    def update(self, todo: Todo) -> Todo:
        self._items[todo.id] = replace(todo)
        return replace(todo)

    def delete(self, todo_id: int) -> bool:
        return self._items.pop(todo_id, None) is not None
