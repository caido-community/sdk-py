"""SDK for AI providers and models."""

from __future__ import annotations

import builtins
from enum import Enum
from typing import TypeVar, cast

from caido_sdk_client.convert.ai import map_to_ai_model, map_to_ai_provider
from caido_sdk_client.errors.all_errors import AllErrors
from caido_sdk_client.errors.misc import (
    InvalidInputError,
    NotFoundUserError,
    OtherUserError,
)
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    AIModelFull,
    AIProviderModels,
    AIProviderModelsById,
    AIProviders,
    CreateAIModel,
    CreateAIProvider,
    CustomAIProviderAPI,
    DeleteAIModel,
    DeleteAIProvider,
    OpenAIProviderAPI,
    TestAIProvider,
    UpdateAIModel,
    UpdateAIProvider,
    XaiProviderAPI,
)
from caido_sdk_client.types.ai import (
    AICustomModel,
    AIModel,
    AIModelCapabilities,
    AIModelLimits,
    AIProvider,
    AIProviderAPI,
    AIProviderAPIKeyAuth,
    AIProviderAuth,
    AIProviderAWSCredentialsAuth,
    AIProviderAWSProfileAuth,
    AIProviderDraft,
    AIProviderKind,
    CreateAIModelOptions,
    CreateAIProviderOptions,
    CustomProviderDraft,
    ListAIModelsOptions,
    OpenAIProviderDraft,
    UpdateAIModelOptions,
    UpdateAIProviderOptions,
    XaiProviderDraft,
)
from caido_sdk_client.types.strings import IdLike
from caido_sdk_client.utils.errors import handle_graphql_error

_E = TypeVar("_E", bound=Enum)


class AIProviderSDK:
    """SDK for AI providers."""

    def __init__(self, graphql: GraphQLClient) -> None:
        self._graphql = graphql

    async def list(self) -> builtins.list[AIProvider]:
        """List all AI providers."""
        raw = await self._graphql.query(AIProviders.Meta.document)
        result = AIProviders.model_validate(raw)
        return [map_to_ai_provider(provider) for provider in result.aiProviders]

    async def get(self, id: IdLike) -> AIProvider | None:
        """Get an AI provider by ID.

        Returns:
            The provider, or None if it does not exist.
        """
        providers = await self.list()
        return next((provider for provider in providers if provider.id == id), None)

    async def create(self, options: CreateAIProviderOptions) -> AIProvider:
        """Create an AI provider.

        Example:
            ```python
            provider = await client.ai.provider.create(
                CreateOpenAIProviderOptions(
                    alias="work",
                    api=AIProviderAPI.OPENAI_RESPONSE,
                    auth=AIProviderAPIKeyAuth(api_key="sk-..."),
                )
            )
            ```
        """
        raw = await self._graphql.mutation(
            CreateAIProvider.Meta.document,
            variables={
                "input": {
                    "alias": options.alias,
                    "auth": _to_auth_input(options.auth),
                    "configuration": _to_configuration_input(
                        options.kind,
                        api=_to_draft_api(options),
                        url=options.url,
                        region=_to_region(options.auth),
                    ),
                }
            },
        )

        payload = CreateAIProvider.model_validate(raw).createAIProvider
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        if payload.provider is None:
            raise OtherUserError("INTERNAL", "createAIProvider returned no provider")
        return map_to_ai_provider(payload.provider)

    async def update(self, id: IdLike, options: UpdateAIProviderOptions) -> AIProvider:
        """Update an AI provider. Fields left out keep their current value.

        Example:
            ```python
            await client.ai.provider.update(
                provider.id,
                UpdateAIProviderOptions(auth=AIProviderAPIKeyAuth(api_key="sk-...")),
            )
            ```
        """
        current = await self.get(id)
        if current is None:
            raise NotFoundUserError()
        _assert_update_fits(current, options)

        region = _to_region(options.auth)
        changes_configuration = (
            options.api is not None or options.url is not None or region is not None
        )

        input: dict[str, object] = {
            "alias": options.alias if options.alias is not None else current.alias,
            "auth": _to_auth_input(options.auth),
            "configuration": _to_configuration_input(
                current.kind,
                api=options.api if options.api is not None else current.api,
                url=options.url if options.url is not None else current.url,
                region=region if region is not None else current.region,
            )
            if changes_configuration
            else None,
        }
        raw = await self._graphql.mutation(
            UpdateAIProvider.Meta.document,
            variables={"id": str(id), "input": _omit_none(input)},
        )

        payload = UpdateAIProvider.model_validate(raw).updateAIProvider
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        if payload.provider is None:
            raise OtherUserError("INTERNAL", "updateAIProvider returned no provider")
        return map_to_ai_provider(payload.provider)

    async def delete(self, id: IdLike) -> None:
        """Delete an AI provider and its custom models."""
        raw = await self._graphql.mutation(
            DeleteAIProvider.Meta.document, variables={"id": str(id)}
        )

        error = DeleteAIProvider.model_validate(raw).deleteAIProvider.error
        if error is not None:
            handle_graphql_error(cast(AllErrors, error))

    async def test(self, target: IdLike | AIProviderDraft) -> None:
        """Check that a provider accepts its credentials, either a saved provider or
        a draft that is not saved yet.

        Raises:
            AIUserError: With the reason when the provider rejects the request.
        """
        if isinstance(target, str):
            input: dict[str, object] = {"id": target}
        else:
            input = {
                "draft": {
                    "auth": _to_auth_input(target.auth),
                    "configuration": _to_configuration_input(
                        target.kind,
                        api=_to_draft_api(target),
                        url=target.url,
                        region=_to_region(target.auth),
                    ),
                }
            }

        raw = await self._graphql.mutation(
            TestAIProvider.Meta.document, variables={"input": input}
        )

        payload = TestAIProvider.model_validate(raw).testAIProvider
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        if payload.success is not True:
            raise OtherUserError("INTERNAL", "testAIProvider did not succeed")


class AIModelSDK:
    """SDK for AI models."""

    def __init__(self, graphql: GraphQLClient) -> None:
        self._graphql = graphql

    async def list(
        self, options: ListAIModelsOptions | None = None
    ) -> builtins.list[AIModel]:
        """List the models of every provider, or of one provider."""
        provider_id = options.provider_id if options is not None else None
        if provider_id is not None:
            raw = await self._graphql.query(
                AIProviderModelsById.Meta.document,
                variables={"providerId": str(provider_id)},
            )
            by_id = AIProviderModelsById.model_validate(raw).aiProviderModelsById
            if by_id is None:
                return []
            return [map_to_ai_model(model) for model in by_id.models]

        raw = await self._graphql.query(AIProviderModels.Meta.document)
        result = AIProviderModels.model_validate(raw)
        return [
            map_to_ai_model(model)
            for provider in result.aiProviderModels
            for model in provider.models
        ]

    async def get(self, id: IdLike) -> AICustomModel | None:
        """Get a custom model by ID.

        Returns:
            The model, or None if it does not exist.
        """
        models = await self.list()
        return next(
            (
                model
                for model in models
                if isinstance(model, AICustomModel) and model.id == id
            ),
            None,
        )

    async def create(self, options: CreateAIModelOptions) -> AICustomModel:
        """Add a custom model to a provider."""
        raw = await self._graphql.mutation(
            CreateAIModel.Meta.document,
            variables={
                "input": {
                    "providerId": str(options.provider_id),
                    "name": options.name,
                    "displayName": options.display_name,
                    "capabilities": _to_capabilities_input(options.capabilities),
                    "limits": _to_limits_input(options.limits),
                    "reasoningEfforts": options.reasoning_efforts,
                }
            },
        )

        payload = CreateAIModel.model_validate(raw).createAIModel
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        return _to_custom_model(payload.model, "createAIModel")

    async def update(self, id: IdLike, options: UpdateAIModelOptions) -> AICustomModel:
        """Update a custom model. Fields left out keep their current value."""
        input: dict[str, object] = {
            "displayName": options.display_name,
            "capabilities": _to_capabilities_input(options.capabilities),
            "limits": _to_limits_input(options.limits),
            "reasoningEfforts": options.reasoning_efforts,
        }
        raw = await self._graphql.mutation(
            UpdateAIModel.Meta.document,
            variables={"id": str(id), "input": _omit_none(input)},
        )

        payload = UpdateAIModel.model_validate(raw).updateAIModel
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        return _to_custom_model(payload.model, "updateAIModel")

    async def delete(self, id: IdLike) -> None:
        """Delete a custom model."""
        raw = await self._graphql.mutation(
            DeleteAIModel.Meta.document, variables={"id": str(id)}
        )

        error = DeleteAIModel.model_validate(raw).deleteAIModel.error
        if error is not None:
            handle_graphql_error(cast(AllErrors, error))


class AISDK:
    """SDK for AI providers and models."""

    provider: AIProviderSDK
    model: AIModelSDK

    def __init__(self, graphql: GraphQLClient) -> None:
        self.provider = AIProviderSDK(graphql)
        self.model = AIModelSDK(graphql)


def _omit_none(input: dict[str, object]) -> dict[str, object]:
    # Null clears some fields, so unset options are left out like undefined in JS.
    return {key: value for key, value in input.items() if value is not None}


def _to_custom_model(node: AIModelFull | None, operation: str) -> AICustomModel:
    if node is None:
        raise OtherUserError("INTERNAL", f"{operation} returned no model")
    model = map_to_ai_model(node)
    if not isinstance(model, AICustomModel):
        raise OtherUserError("INTERNAL", f"{operation} returned a catalog model")
    return model


def _to_capabilities_input(
    capabilities: AIModelCapabilities | None,
) -> dict[str, object] | None:
    if capabilities is None:
        return None
    return {
        "compaction": capabilities.compaction,
        "reasoning": capabilities.reasoning,
        "structuredOutput": capabilities.structured_output,
        "temperature": capabilities.temperature,
        "toolCalling": capabilities.tool_calling,
    }


def _to_limits_input(limits: AIModelLimits | None) -> dict[str, object] | None:
    if limits is None:
        return None
    return {"context": limits.context, "output": limits.output}


def _to_auth_input(auth: AIProviderAuth | None) -> dict[str, object] | None:
    match auth:
        case None:
            return None
        case AIProviderAPIKeyAuth():
            return {"apiKey": {"apiKey": auth.api_key}}
        case AIProviderAWSCredentialsAuth():
            return {
                "aws": {
                    "accessKeyId": auth.access_key_id,
                    "secretAccessKey": auth.secret_access_key,
                    "sessionToken": auth.session_token,
                }
            }
        case AIProviderAWSProfileAuth():
            return {"awsProfile": {"profile": auth.profile}}


def _to_region(auth: AIProviderAuth | None) -> str | None:
    if auth is not None and not isinstance(auth, AIProviderAPIKeyAuth):
        return auth.region
    return None


def _to_draft_api(draft: AIProviderDraft) -> AIProviderAPI | None:
    match draft:
        case OpenAIProviderDraft() | XaiProviderDraft() | CustomProviderDraft():
            return draft.api
        case _:
            return None


def _to_configuration_input(
    kind: AIProviderKind,
    *,
    api: AIProviderAPI | None,
    url: str | None,
    region: str | None,
) -> dict[str, object]:
    match kind:
        case AIProviderKind.ANTHROPIC:
            return {"anthropic": {"url": url}}
        case AIProviderKind.GEMINI:
            return {"gemini": {"url": url}}
        case AIProviderKind.OPENROUTER:
            return {"openRouter": {"url": url}}
        case AIProviderKind.OPENAI:
            return {
                "openAI": {
                    "api": _to_completion_or_response(
                        api,
                        AIProviderAPI.OPENAI_COMPLETION,
                        AIProviderAPI.OPENAI_RESPONSE,
                        OpenAIProviderAPI,
                    ),
                    "url": url,
                }
            }
        case AIProviderKind.XAI:
            return {
                "xai": {
                    "api": _to_completion_or_response(
                        api,
                        AIProviderAPI.XAI_COMPLETION,
                        AIProviderAPI.XAI_RESPONSE,
                        XaiProviderAPI,
                    ),
                    "url": url,
                }
            }
        case AIProviderKind.BEDROCK:
            if region is None:
                raise InvalidInputError("Bedrock providers need a region")
            return {"bedrock": {"region": region, "url": url}}
        case AIProviderKind.CUSTOM:
            if url is None:
                raise InvalidInputError("Custom providers need a url")
            return {"custom": {"api": _to_custom_api(api), "url": url}}
        case AIProviderKind.CHATGPT:
            raise InvalidInputError("ChatGPT providers can only be configured in Caido")


def _to_completion_or_response(
    api: AIProviderAPI | None,
    completion: AIProviderAPI,
    response: AIProviderAPI,
    values: type[_E],
) -> _E:
    if api == completion:
        return values["COMPLETION"]
    if api == response:
        return values["RESPONSE"]
    raise InvalidInputError(f"Use {completion} or {response} as the api")


def _to_custom_api(api: AIProviderAPI | None) -> CustomAIProviderAPI:
    custom = next((value for value in CustomAIProviderAPI if value == api), None)
    if custom is None:
        raise InvalidInputError(f"Custom providers cannot use the {api} api")
    return custom


def _assert_update_fits(provider: AIProvider, options: UpdateAIProviderOptions) -> None:
    takes_aws_auth = provider.kind == AIProviderKind.BEDROCK
    is_aws_auth = options.auth is not None and not isinstance(
        options.auth, AIProviderAPIKeyAuth
    )
    if options.auth is not None and takes_aws_auth != is_aws_auth:
        raise InvalidInputError(
            "Bedrock providers take AWS auth"
            if takes_aws_auth
            else "Only Bedrock providers take AWS auth"
        )
    takes_api = provider.kind in (
        AIProviderKind.OPENAI,
        AIProviderKind.XAI,
        AIProviderKind.CUSTOM,
    )
    if options.api is not None and not takes_api:
        raise InvalidInputError("api only applies to OpenAI, xAI and custom providers")
