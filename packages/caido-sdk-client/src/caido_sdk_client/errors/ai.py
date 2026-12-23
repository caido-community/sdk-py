"""AI errors."""

from __future__ import annotations

from caido_sdk_client.errors.base import BaseError
from caido_sdk_client.types.ai import AIErrorReason


class AIUserError(BaseError):
    code: str
    reason: AIErrorReason

    def __init__(self, code: str, reason: AIErrorReason, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.reason = reason
