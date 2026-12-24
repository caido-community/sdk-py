"""Health check errors."""

from __future__ import annotations

from caido_sdk_client.errors.base import BaseError


class InstanceNotReadyError(BaseError):
    """Error thrown when the instance is not ready after exhausting all retry attempts."""

    attempts: int

    def __init__(self, attempts: int) -> None:
        super().__init__(f"Instance not ready after {attempts} attempts")
        self.attempts = attempts


class UnsupportedVersionError(BaseError):
    """Error thrown when the instance runs a Caido version older than the SDK supports."""

    version: str
    minimum_version: str

    def __init__(self, version: str, minimum_version: str) -> None:
        super().__init__(
            f"Caido {version} is not supported, this SDK requires Caido {minimum_version} or newer"
        )
        self.version = version
        self.minimum_version = minimum_version
