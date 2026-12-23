"""Miscellaneous errors."""

from __future__ import annotations

from caido_sdk_client.errors.base import BaseError
from caido_sdk_client.graphql.__generated__.schema import RankErrorReason


class NotFoundUserError(BaseError):
    def __init__(self) -> None:
        super().__init__("This resource does not exist")


class ReadOnlyUserError(BaseError):
    def __init__(self) -> None:
        super().__init__("This resource is read-only")


class OtherUserError(BaseError):
    def __init__(self, code: str, message: str | None = None) -> None:
        if message is not None:
            super().__init__(message)
        else:
            super().__init__(f"An unknown user error occured: {code!r}")


class RankUserError(BaseError):
    def __init__(self, code: str, rank_reason: RankErrorReason) -> None:
        super().__init__(f"Ranking failed: {code}: {rank_reason!s}")


class InvalidInputError(BaseError):
    """Error raised when the SDK receives an invalid local input."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
