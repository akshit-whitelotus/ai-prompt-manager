"""
undo_service.py
================

Business logic for undo/redo support.

The undo stack stores lightweight, in-memory "action" records, each
holding a callable used to reverse the action (undo) and a callable
used to reapply it (redo). Callers (typically PromptService) push an
action immediately after performing it.

The stack intentionally lives only in memory: undo/redo history is a
per-session convenience, not a durable audit trail (that role belongs
to ActivityService and VersionService).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from utils.decorators import log_execution
from utils.exceptions import RedoError, UndoError
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(slots=True)
class Action:
    """
    A single reversible action.

    Attributes:
        description:
            Human-readable description of the action.
        undo:
            Callable that reverses the action.
        redo:
            Callable that reapplies the action.
        timestamp:
            When the action was recorded.
    """

    description: str
    undo: Callable[[], None]
    redo: Callable[[], None]
    timestamp: str


class UndoService:
    """
    Service responsible for maintaining undo/redo history.
    """

    def __init__(self, max_history: int = 100) -> None:
        """
        Initialize the UndoService.

        Args:
            max_history:
                Maximum number of actions retained on the undo stack.
        """
        self._max_history = max_history
        self._undo_stack: list[Action] = []
        self._redo_stack: list[Action] = []

    @log_execution
    def push(
        self,
        description: str,
        undo: Callable[[], None],
        redo: Callable[[], None],
    ) -> None:
        """
        Record a new reversible action.

        Pushing a new action clears the redo stack, matching standard
        undo/redo semantics (redoing an old branch after a new action
        no longer makes sense).
        """
        action = Action(
            description=description,
            undo=undo,
            redo=redo,
            timestamp=Helper.current_timestamp(),
        )
        self._undo_stack.append(action)
        if len(self._undo_stack) > self._max_history:
            self._undo_stack = self._undo_stack[-self._max_history :]
        self._redo_stack.clear()

    @log_execution
    def undo(self) -> str:
        """
        Undo the most recent action.

        Returns:
            Description of the undone action.

        Raises:
            UndoError:
                If there is nothing to undo.
        """
        if not self._undo_stack:
            raise UndoError("Nothing to undo.")
        action = self._undo_stack.pop()
        action.undo()
        self._redo_stack.append(action)
        logger.info("Undid action: %s", action.description)
        return action.description

    @log_execution
    def redo(self) -> str:
        """
        Redo the most recently undone action.

        Returns:
            Description of the redone action.

        Raises:
            RedoError:
                If there is nothing to redo.
        """
        if not self._redo_stack:
            raise RedoError("Nothing to redo.")
        action = self._redo_stack.pop()
        action.redo()
        self._undo_stack.append(action)
        logger.info("Redid action: %s", action.description)
        return action.description

    @log_execution
    def can_undo(self) -> bool:
        """
        Determine whether an undo operation is available.
        """
        return bool(self._undo_stack)

    @log_execution
    def can_redo(self) -> bool:
        """
        Determine whether a redo operation is available.
        """
        return bool(self._redo_stack)

    @log_execution
    def history(self) -> list[str]:
        """
        Return descriptions of all actions currently on the undo
        stack, most recent last.
        """
        return [action.description for action in self._undo_stack]

    @log_execution
    def clear(self) -> None:
        """
        Clear both the undo and redo stacks.
        """
        self._undo_stack.clear()
        self._redo_stack.clear()