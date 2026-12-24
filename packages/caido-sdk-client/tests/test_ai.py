"""Tests for the AI SDK."""

from __future__ import annotations

import pytest
from caido_sdk_client import Client
from caido_sdk_client.errors import AIUserError
from caido_sdk_client.types import (
    AIModelCapabilities,
    AIModelCapabilitySupport,
    AIModelLimits,
    AIModelSource,
    AIProviderAPI,
    AIProviderAPIKeyAuth,
    AIProviderKind,
    CreateAIModelOptions,
    CreateCustomProviderOptions,
    ListAIModelsOptions,
    UpdateAIModelOptions,
    UpdateAIProviderOptions,
)

UNREACHABLE_URL = "http://127.0.0.1:1/v1"


async def test_create_update_test_and_delete_provider(caido: Client) -> None:
    """Create, update, test and delete a provider."""
    created = await caido.ai.provider.create(
        CreateCustomProviderOptions(
            alias="sdk-test-provider",
            api=AIProviderAPI.OPENAI_COMPLETION,
            url=UNREACHABLE_URL,
            auth=AIProviderAPIKeyAuth(api_key="sdk-test-key"),
        )
    )
    assert created.alias == "sdk-test-provider"
    assert created.kind == AIProviderKind.CUSTOM
    assert created.api == AIProviderAPI.OPENAI_COMPLETION
    assert created.url == UNREACHABLE_URL
    assert await caido.ai.provider.get(created.id) == created

    moved = await caido.ai.provider.update(
        created.id, UpdateAIProviderOptions(url="http://127.0.0.1:2/v1")
    )
    assert moved.api == AIProviderAPI.OPENAI_COMPLETION
    assert moved.url == "http://127.0.0.1:2/v1"

    with pytest.raises(AIUserError):
        await caido.ai.provider.test(created.id)

    await caido.ai.provider.delete(created.id)
    assert await caido.ai.provider.get(created.id) is None


async def test_create_update_and_delete_custom_model(caido: Client) -> None:
    """Create, update and delete a custom model."""
    provider = await caido.ai.provider.create(
        CreateCustomProviderOptions(
            alias="sdk-test-model-provider",
            api=AIProviderAPI.OPENAI_RESPONSE,
            url=UNREACHABLE_URL,
        )
    )

    model = await caido.ai.model.create(
        CreateAIModelOptions(
            provider_id=provider.id,
            name="sdk-test-model",
            display_name="SDK Test Model",
            capabilities=AIModelCapabilities(
                compaction=AIModelCapabilitySupport.UNKNOWN,
                reasoning=AIModelCapabilitySupport.SUPPORTED,
                structured_output=AIModelCapabilitySupport.UNKNOWN,
                temperature=AIModelCapabilitySupport.UNKNOWN,
                tool_calling=AIModelCapabilitySupport.SUPPORTED,
            ),
            limits=AIModelLimits(context=1000),
        )
    )
    assert model.source == AIModelSource.CUSTOM
    assert model.provider_id == provider.id
    assert model.limits == AIModelLimits(context=1000)
    assert await caido.ai.model.list(ListAIModelsOptions(provider_id=provider.id)) == [
        model
    ]

    updated = await caido.ai.model.update(
        model.id, UpdateAIModelOptions(display_name="SDK Test Model 2")
    )
    assert updated.display_name == "SDK Test Model 2"
    assert await caido.ai.model.get(model.id) == updated

    await caido.ai.model.delete(model.id)
    assert await caido.ai.model.get(model.id) is None

    await caido.ai.provider.delete(provider.id)
