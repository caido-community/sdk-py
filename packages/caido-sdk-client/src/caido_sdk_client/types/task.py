"""Task-related types."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from caido_sdk_client.sdks.task import Task


class TaskStatus(StrEnum):
    """How a task ended."""

    CANCELLED = "CANCELLED"
    DONE = "DONE"
    ERROR = "ERROR"


@dataclass(frozen=True, slots=True)
class TaskResult:
    """Result of a finished task from the FinishedTask subscription."""

    task: Task
    status: TaskStatus
    error: dict[str, str] | None = None
    """Error payload when status is ERROR; typically has a 'code' key."""
