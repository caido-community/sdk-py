"""Tests for AI provider inputs."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from caido_sdk_client.errors import InvalidInputError
from caido_sdk_client.sdks.ai import (
    _assert_update_fits,
    _to_auth_input,
    _to_configuration_input,
)
from caido_sdk_client.types import Id
from caido_sdk_client.types.ai import (
    AIProvider,
    AIProviderAPI,
    AIProviderAPIKeyAuth,
    AIProviderAuthStatus,
    AIProviderAWSCredentialsAuth,
    AIProviderKind,
    UpdateAIProviderOptions,
)


def _provider(kind: AIProviderKind, api: AIProviderAPI) -> AIProvider:
    now = datetime.now(timezone.utc)
    return AIProvider(
        id=Id("1"),
        alias="test",
        kind=kind,
        api=api,
        url=None,
        region=None,
        auth_status=AIProviderAuthStatus.VALID,
        created_at=now,
        updated_at=now,
    )


def test_auth_secrets_are_not_in_repr() -> None:
    api_key = AIProviderAPIKeyAuth(api_key="sk-secret")
    aws = AIProviderAWSCredentialsAuth(
        region="us-east-1",
        access_key_id="AKIA",
        secret_access_key="aws-secret",
        session_token="aws-token",
    )

    assert "sk-secret" not in repr(api_key)
    assert "aws-secret" not in repr(aws)
    assert "aws-token" not in repr(aws)


def test_maps_openai_api_to_configuration() -> None:
    configuration = _to_configuration_input(
        AIProviderKind.OPENAI,
        api=AIProviderAPI.OPENAI_RESPONSE,
        url=None,
        region=None,
    )

    assert configuration == {"openAI": {"api": "RESPONSE", "url": None}}


def test_maps_xai_api_to_configuration() -> None:
    configuration = _to_configuration_input(
        AIProviderKind.XAI,
        api=AIProviderAPI.XAI_COMPLETION,
        url="https://x.example",
        region=None,
    )

    assert configuration == {"xai": {"api": "COMPLETION", "url": "https://x.example"}}


def test_rejects_an_api_of_another_kind() -> None:
    with pytest.raises(InvalidInputError):
        _to_configuration_input(
            AIProviderKind.OPENAI,
            api=AIProviderAPI.XAI_RESPONSE,
            url=None,
            region=None,
        )


def test_maps_bedrock_region_to_configuration() -> None:
    configuration = _to_configuration_input(
        AIProviderKind.BEDROCK, api=None, url=None, region="eu-west-1"
    )

    assert configuration == {"bedrock": {"region": "eu-west-1", "url": None}}


def test_requires_a_region_for_bedrock() -> None:
    with pytest.raises(InvalidInputError):
        _to_configuration_input(AIProviderKind.BEDROCK, api=None, url=None, region=None)


def test_maps_aws_credentials_to_auth() -> None:
    auth = AIProviderAWSCredentialsAuth(
        region="us-east-1", access_key_id="AKIA", secret_access_key="secret"
    )

    assert _to_auth_input(auth) == {
        "aws": {
            "accessKeyId": "AKIA",
            "secretAccessKey": "secret",
            "sessionToken": None,
        }
    }


def test_rejects_aws_auth_on_an_api_key_provider() -> None:
    provider = _provider(AIProviderKind.ANTHROPIC, AIProviderAPI.ANTHROPIC)
    options = UpdateAIProviderOptions(
        auth=AIProviderAWSCredentialsAuth(
            region="us-east-1", access_key_id="AKIA", secret_access_key="secret"
        )
    )

    with pytest.raises(InvalidInputError):
        _assert_update_fits(provider, options)


def test_rejects_api_key_auth_on_bedrock() -> None:
    provider = _provider(AIProviderKind.BEDROCK, AIProviderAPI.BEDROCK)
    options = UpdateAIProviderOptions(auth=AIProviderAPIKeyAuth(api_key="sk"))

    with pytest.raises(InvalidInputError):
        _assert_update_fits(provider, options)


def test_rejects_api_on_a_provider_without_one() -> None:
    provider = _provider(AIProviderKind.GEMINI, AIProviderAPI.GEMINI)
    options = UpdateAIProviderOptions(api=AIProviderAPI.OPENAI_RESPONSE)

    with pytest.raises(InvalidInputError):
        _assert_update_fits(provider, options)
