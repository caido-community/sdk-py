"""Conversion helpers for replay placeholder GraphQL fragments and inputs."""

from __future__ import annotations

from caido_sdk_client.graphql.__generated__.schema import (
    ReplayEnvironmentPreprocessorFull,
    ReplayPlaceholderFull,
    ReplayPrefixPreprocessorFull,
    ReplayPreprocessorFull,
    ReplaySuffixPreprocessorFull,
    ReplayUrlEncodePreprocessorFull,
    ReplayWorkflowPreprocessorFull,
)
from caido_sdk_client.types.replay_session import (
    ReplayEnvironmentPreprocessor,
    ReplayPlaceholder,
    ReplayPrefixPreprocessor,
    ReplayPreprocessor,
    ReplayRange,
    ReplaySuffixPreprocessor,
    ReplayUrlEncodePreprocessor,
    ReplayWorkflowPreprocessor,
)
from caido_sdk_client.types.strings import Id


def map_to_replay_placeholder(node: ReplayPlaceholderFull) -> ReplayPlaceholder:
    """Convert a ReplayPlaceholderFull fragment to a public ReplayPlaceholder."""
    return ReplayPlaceholder(
        input_range=ReplayRange(start=node.inputRange.start, end=node.inputRange.end),
        output_range=ReplayRange(
            start=node.outputRange.start, end=node.outputRange.end
        ),
        preprocessors=[
            mapped
            for preprocessor in node.preprocessors
            if (mapped := _map_to_replay_preprocessor(preprocessor)) is not None
        ],
    )


def _map_to_replay_preprocessor(
    node: ReplayPreprocessorFull,
) -> ReplayPreprocessor | None:
    options = node.options
    match options:
        case ReplayPrefixPreprocessorFull():
            return ReplayPrefixPreprocessor(value=options.value)
        case ReplaySuffixPreprocessorFull():
            return ReplaySuffixPreprocessor(value=options.value)
        case ReplayUrlEncodePreprocessorFull():
            return ReplayUrlEncodePreprocessor(
                non_ascii=options.nonAscii, charset=options.charset
            )
        case ReplayWorkflowPreprocessorFull():
            return ReplayWorkflowPreprocessor(workflow_id=Id(options.id))
        case ReplayEnvironmentPreprocessorFull():
            return ReplayEnvironmentPreprocessor(variable_name=options.variableName)
        case _:
            return None


def to_replay_placeholder_input(placeholder: ReplayPlaceholder) -> dict[str, object]:
    """Convert a public ReplayPlaceholder to a ReplayPlaceholderInput."""
    return {
        "inputRange": {
            "start": placeholder.input_range.start,
            "end": placeholder.input_range.end,
        },
        "outputRange": {
            "start": placeholder.output_range.start,
            "end": placeholder.output_range.end,
        },
        "preprocessors": [
            _to_replay_preprocessor_input(preprocessor)
            for preprocessor in (
                placeholder.preprocessors
                if placeholder.preprocessors is not None
                else []
            )
        ],
    }


def _to_replay_preprocessor_input(
    preprocessor: ReplayPreprocessor,
) -> dict[str, object]:
    match preprocessor:
        case ReplayPrefixPreprocessor():
            return {"options": {"prefix": {"value": preprocessor.value}}}
        case ReplaySuffixPreprocessor():
            return {"options": {"suffix": {"value": preprocessor.value}}}
        case ReplayUrlEncodePreprocessor():
            return {
                "options": {
                    "urlEncode": {
                        "nonAscii": preprocessor.non_ascii,
                        "charset": preprocessor.charset,
                    }
                }
            }
        case ReplayWorkflowPreprocessor():
            return {"options": {"workflow": {"id": str(preprocessor.workflow_id)}}}
        case ReplayEnvironmentPreprocessor():
            return {
                "options": {"environment": {"variableName": preprocessor.variable_name}}
            }
