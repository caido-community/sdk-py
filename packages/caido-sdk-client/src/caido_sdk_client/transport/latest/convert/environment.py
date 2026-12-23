"""Conversion helpers for environment-related GraphQL fragments."""

from __future__ import annotations

from typing import Union

from caido_sdk_client.graphql.__generated__.schema import (
    EnvironmentFull,
    SelectEnvironmentSelectenvironmentEnvironment,
)
from caido_sdk_client.types import (
    Environment,
    EnvironmentVariable,
    EnvironmentVariableKind,
)
from caido_sdk_client.types.strings import Id


def map_to_environment(
    node: Union[EnvironmentFull, SelectEnvironmentSelectenvironmentEnvironment],
) -> Environment:
    """Convert an Environment fragment into the public Environment type."""
    return Environment(
        id=Id(node.id),
        name=node.name,
        version=node.version,
        variables=[
            EnvironmentVariable(
                name=v.name, value=v.value, kind=EnvironmentVariableKind(v.kind)
            )
            for v in node.variables
        ],
    )
