"""Conversion helpers for pipeline strategy GraphQL fragments and inputs."""

from __future__ import annotations

from caido_sdk_client.graphql.__generated__.schema import (
    PipelineStrategyFull,
    PipelineStrategyFullPipelineStrategyLastByteSynchronization,
    PipelineStrategyFullPipelineStrategySequential,
    PipelineStrategyFullPipelineStrategySinglePacketAttack,
)
from caido_sdk_client.types.replay_session import (
    PipelineFailureBehavior,
    PipelineStrategyLastByteSynchronizationOptions,
    PipelineStrategyOptions,
    PipelineStrategySequentialOptions,
    PipelineStrategySinglePacketAttackOptions,
)


def map_to_pipeline_strategy(
    node: PipelineStrategyFull,
) -> PipelineStrategyOptions | None:
    """Convert a PipelineStrategyFull fragment to public pipeline strategy options."""
    match node:
        case PipelineStrategyFullPipelineStrategySequential():
            return PipelineStrategySequentialOptions(
                abort_on_failure=node.abortOnFailure,
            )
        case PipelineStrategyFullPipelineStrategyLastByteSynchronization():
            return PipelineStrategyLastByteSynchronizationOptions(
                failure_behavior=PipelineFailureBehavior(node.failureBehavior.value),
            )
        case PipelineStrategyFullPipelineStrategySinglePacketAttack():
            return PipelineStrategySinglePacketAttackOptions(
                convert_to_http2=node.convertToHttp2,
                failure_behavior=PipelineFailureBehavior(node.failureBehavior.value),
            )
        case _:
            return None


def to_pipeline_strategy_input(strategy: PipelineStrategyOptions) -> dict[str, object]:
    """Convert public pipeline strategy options to a PipelineStrategyInput."""
    match strategy:
        case PipelineStrategySequentialOptions():
            return {"sequential": {"abortOnFailure": strategy.abort_on_failure}}
        case PipelineStrategyLastByteSynchronizationOptions():
            return {
                "lastByteSynchronization": {
                    "failureBehavior": strategy.failure_behavior.value
                },
            }
        case PipelineStrategySinglePacketAttackOptions():
            return {
                "singlePacketAttack": {
                    "convertToHttp2": strategy.convert_to_http2,
                    "failureBehavior": strategy.failure_behavior.value,
                },
            }
