"""Types for the health of a Caido instance."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict


@dataclass(frozen=True, slots=True)
class Health:
    """Health status of a Caido instance."""

    name: str
    version: str
    ready: bool


class _HealthSchema(BaseModel):
    model_config = ConfigDict(strict=True)

    name: str
    version: str
    ready: bool


def parse_health(response: object) -> Health:
    """Validate a `/health` response.

    Raises:
        pydantic.ValidationError: If the response is not a health payload.
    """
    schema = _HealthSchema.model_validate(response)
    return Health(name=schema.name, version=schema.version, ready=schema.ready)


@dataclass(frozen=True, slots=True)
class ReadyOptions:
    """Options for the ready() method."""

    interval: int = 5000
    """Interval between health checks in milliseconds."""

    retries: int = 5
    """Maximum number of retries before giving up."""

    timeout: int = 5000
    """Per-request timeout in milliseconds."""


@dataclass(frozen=True, slots=True)
class ConnectOptions:
    """Options for the connect() method."""

    ready: ReadyOptions | bool = True
    """Whether to wait for the instance to be ready after authentication.

    If True, uses default ready options.
    If False, skips the ready check.
    If a ReadyOptions object, uses those options for the ready check.
    """
