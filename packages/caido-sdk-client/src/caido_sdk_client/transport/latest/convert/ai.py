"""AI provider and model conversion helpers."""

from __future__ import annotations

from datetime import datetime

from caido_sdk_client.graphql.__generated__.schema import (
    AIModelFull,
    AIModelFullCapabilities,
    AIModelFullLimits,
    AIProviderFull,
)
from caido_sdk_client.graphql.__generated__.schema import (
    AIModelSource as AIModelSourceGql,
)
from caido_sdk_client.types.ai import (
    AICatalogModel,
    AICustomModel,
    AIModel,
    AIModelCapabilities,
    AIModelCapabilitySupport,
    AIModelLimits,
    AIProvider,
    AIProviderAPI,
    AIProviderAuthStatus,
    AIProviderKind,
    AIReasoningEffort,
)
from caido_sdk_client.types.strings import Id


def map_to_ai_provider(node: AIProviderFull) -> AIProvider:
    return AIProvider(
        id=Id(node.id),
        alias=node.alias,
        kind=AIProviderKind(node.kind.value),
        api=AIProviderAPI(node.api.value),
        url=node.url,
        region=node.region,
        auth_status=AIProviderAuthStatus(node.authStatus.value),
        created_at=datetime.fromisoformat(node.createdAt),
        updated_at=datetime.fromisoformat(node.updatedAt),
    )


def map_to_ai_model(node: AIModelFull) -> AIModel:
    provider_id = Id(node.providerId)
    capabilities = _map_to_ai_model_capabilities(node.capabilities)
    limits = _map_to_ai_model_limits(node.limits)
    reasoning_efforts = [
        AIReasoningEffort(effort.value) for effort in node.reasoningEfforts or []
    ]

    if node.source == AIModelSourceGql.CUSTOM and node.id is not None:
        return AICustomModel(
            provider_id=provider_id,
            name=node.name,
            display_name=node.displayName,
            capabilities=capabilities,
            limits=limits,
            reasoning_efforts=reasoning_efforts,
            id=Id(node.id),
        )
    return AICatalogModel(
        provider_id=provider_id,
        name=node.name,
        display_name=node.displayName,
        capabilities=capabilities,
        limits=limits,
        reasoning_efforts=reasoning_efforts,
    )


def _map_to_ai_model_capabilities(
    capabilities: AIModelFullCapabilities,
) -> AIModelCapabilities:
    return AIModelCapabilities(
        compaction=AIModelCapabilitySupport(capabilities.compaction.value),
        reasoning=AIModelCapabilitySupport(capabilities.reasoning.value),
        structured_output=AIModelCapabilitySupport(capabilities.structuredOutput.value),
        temperature=AIModelCapabilitySupport(capabilities.temperature.value),
        tool_calling=AIModelCapabilitySupport(capabilities.toolCalling.value),
    )


def _map_to_ai_model_limits(limits: AIModelFullLimits | None) -> AIModelLimits | None:
    if limits is None:
        return None
    return AIModelLimits(context=limits.context, output=limits.output)
