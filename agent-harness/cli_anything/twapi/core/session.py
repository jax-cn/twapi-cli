"""Session management with undo/redo for twapi CLI.

Tracks write operations (tweet, like, follow, etc.) so they can be
undone where the API supports it (e.g., unlike, unfollow, delete tweet).
"""
import copy
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Action:
    """A recorded write action that may be reversible."""
    action_type: str  # e.g. "like", "follow", "create_tweet"
    params: dict      # parameters used
    result: dict      # API response
    reversible: bool = True


class Session:
    """Stateful session tracking write operations with undo/redo."""

    REVERSE_MAP = {
        "like": "unlike",
        "unlike": "like",
        "follow": "unfollow",
        "unfollow": "follow",
        "create_tweet": "delete_tweet",
        "retweet": None,  # no API for un-retweet
        "send_dm": None,
    }

    def __init__(self) -> None:
        self._history: list[Action] = []
        self._redo_stack: list[Action] = []
        self._snapshots: list[list[Action]] = []

    def record(self, action_type: str, params: dict, result: dict) -> Action:
        """Record a write action."""
        reversible = self.REVERSE_MAP.get(action_type) is not None
        action = Action(
            action_type=action_type,
            params=params,
            result=result,
            reversible=reversible,
        )
        self._history.append(action)
        self._redo_stack.clear()
        return action

    def undo(self) -> Optional[Action]:
        """Pop the last action for undo. Returns the action to reverse, or None."""
        if not self._history:
            return None
        action = self._history.pop()
        self._redo_stack.append(action)
        return action

    def redo(self) -> Optional[Action]:
        """Re-apply the last undone action. Returns the action to re-execute, or None."""
        if not self._redo_stack:
            return None
        action = self._redo_stack.pop()
        self._history.append(action)
        return action

    def snapshot(self) -> int:
        """Save current state as a snapshot. Returns snapshot index."""
        self._snapshots.append(copy.deepcopy(self._history))
        return len(self._snapshots) - 1

    def restore(self, index: int) -> None:
        """Restore session to a previous snapshot."""
        if index < 0 or index >= len(self._snapshots):
            raise IndexError(f"Snapshot {index} not found")
        self._history = copy.deepcopy(self._snapshots[index])
        self._redo_stack.clear()

    @property
    def history(self) -> list[Action]:
        return list(self._history)

    @property
    def can_undo(self) -> bool:
        return len(self._history) > 0

    @property
    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0
