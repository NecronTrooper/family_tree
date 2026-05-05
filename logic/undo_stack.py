"""
Undo stack — LIFO command queue with size limit.
"""

from collections import deque
from logic.commands import BaseCommand


class UndoStack:
    """LIFO stack for undo commands."""
    MAX_SIZE = 10

    def __init__(self):
        self._stack: deque[BaseCommand] = deque(maxlen=self.MAX_SIZE)

    def push(self, command: BaseCommand) -> None:
        """Add command to stack. Oldest command is evicted if > MAX_SIZE."""
        self._stack.append(command)

    def undo(self) -> BaseCommand | None:
        """Pop and return the top command, or None if empty."""
        try:
            return self._stack.pop()
        except IndexError:
            return None

    def can_undo(self) -> bool:
        """Return True if there are commands to undo."""
        return len(self._stack) > 0

    def peek_description(self) -> str | None:
        """Return the description of the top command without removing it."""
        if len(self._stack) == 0:
            return None
        return self._stack[-1].description
