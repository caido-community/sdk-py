"""AI provider and model types."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Literal, TypeAlias

from caido_sdk_client.types.strings import Id, IdLike


class AIErrorReason(StrEnum):
    """Why an AI request failed."""

    INVALID_AUTHENTICATION = "INVALID_AUTHENTICATION"
    KIND_TAKEN = "KIND_TAKEN"
    PROVIDER_ERROR = "PROVIDER_ERROR"
    REQUEST_MALFORMED = "REQUEST_MALFORMED"
    SIGN_IN_DENIED = "SIGN_IN_DENIED"
    SIGN_IN_EXPIRED = "SIGN_IN_EXPIRED"


class AIProviderKind(StrEnum):
    """Kind of AI provider."""

    ANTHROPIC = "ANTHROPIC"
    BEDROCK = "BEDROCK"
    CHATGPT = "CHATGPT"
    CUSTOM = "CUSTOM"
    GEMINI = "GEMINI"
    OPENAI = "OPENAI"
    OPENROUTER = "OPENROUTER"
    XAI = "XAI"


class AIProviderAPI(StrEnum):
    """API used to talk to an AI provider."""

    ANTHROPIC = "ANTHROPIC"
    BEDROCK = "BEDROCK"
    CHATGPT_RESPONSE = "CHATGPT_RESPONSE"
    GEMINI = "GEMINI"
    OPENAI_COMPLETION = "OPENAI_COMPLETION"
    OPENAI_RESPONSE = "OPENAI_RESPONSE"
    OPENROUTER = "OPENROUTER"
    XAI_COMPLETION = "XAI_COMPLETION"
    XAI_RESPONSE = "XAI_RESPONSE"


class AIProviderAuthStatus(StrEnum):
    """Whether the credentials of an AI provider were accepted."""

    INVALID = "INVALID"
    UNVERIFIED = "UNVERIFIED"
    VALID = "VALID"


@dataclass(frozen=True, slots=True)
class AIProvider:
    """An AI provider configured on the instance. Credentials are never returned."""

    id: Id
    alias: str
    kind: AIProviderKind
    api: AIProviderAPI
    url: str | None
    region: str | None
    auth_status: AIProviderAuthStatus
    created_at: datetime
    updated_at: datetime


class AIProviderAuthKind(StrEnum):
    """How an AI provider authenticates."""

    API_KEY = "API_KEY"
    AWS = "AWS"
    AWS_PROFILE = "AWS_PROFILE"


@dataclass(frozen=True, slots=True)
class AIProviderAPIKeyAuth:
    """API key of an AI provider."""

    api_key: str = field(repr=False)
    kind: Literal[AIProviderAuthKind.API_KEY] = AIProviderAuthKind.API_KEY


@dataclass(frozen=True, slots=True)
class AIProviderAWSCredentialsAuth:
    """AWS credentials and region of a Bedrock provider."""

    region: str
    access_key_id: str
    secret_access_key: str = field(repr=False)
    session_token: str | None = field(default=None, repr=False)
    kind: Literal[AIProviderAuthKind.AWS] = AIProviderAuthKind.AWS


@dataclass(frozen=True, slots=True)
class AIProviderAWSProfileAuth:
    """AWS profile and region of a Bedrock provider."""

    region: str
    profile: str
    """Name of a profile in the AWS config of the machine running Caido"""
    kind: Literal[AIProviderAuthKind.AWS_PROFILE] = AIProviderAuthKind.AWS_PROFILE


AIProviderAWSAuth: TypeAlias = AIProviderAWSCredentialsAuth | AIProviderAWSProfileAuth
"""AWS credentials or an AWS profile, with the region of a Bedrock provider."""

AIProviderAuth: TypeAlias = AIProviderAPIKeyAuth | AIProviderAWSAuth
"""Credentials of an AI provider. Bedrock providers take AWS auth, every other
provider takes an API key."""


@dataclass(frozen=True, slots=True)
class AnthropicProviderDraft:
    auth: AIProviderAPIKeyAuth
    url: str | None = None
    kind: Literal[AIProviderKind.ANTHROPIC] = AIProviderKind.ANTHROPIC


@dataclass(frozen=True, slots=True)
class BedrockProviderDraft:
    auth: AIProviderAWSAuth
    url: str | None = None
    kind: Literal[AIProviderKind.BEDROCK] = AIProviderKind.BEDROCK


@dataclass(frozen=True, slots=True)
class CustomProviderDraft:
    """Provider that serves one of the supported APIs from its own URL."""

    api: AIProviderAPI
    """Any API except `BEDROCK` and `CHATGPT_RESPONSE`"""
    url: str
    auth: AIProviderAPIKeyAuth | None = None
    kind: Literal[AIProviderKind.CUSTOM] = AIProviderKind.CUSTOM


@dataclass(frozen=True, slots=True)
class GeminiProviderDraft:
    auth: AIProviderAPIKeyAuth
    url: str | None = None
    kind: Literal[AIProviderKind.GEMINI] = AIProviderKind.GEMINI


@dataclass(frozen=True, slots=True)
class OpenAIProviderDraft:
    api: Literal[AIProviderAPI.OPENAI_COMPLETION, AIProviderAPI.OPENAI_RESPONSE]
    auth: AIProviderAPIKeyAuth
    url: str | None = None
    kind: Literal[AIProviderKind.OPENAI] = AIProviderKind.OPENAI


@dataclass(frozen=True, slots=True)
class OpenRouterProviderDraft:
    auth: AIProviderAPIKeyAuth
    url: str | None = None
    kind: Literal[AIProviderKind.OPENROUTER] = AIProviderKind.OPENROUTER


@dataclass(frozen=True, slots=True)
class XaiProviderDraft:
    api: Literal[AIProviderAPI.XAI_COMPLETION, AIProviderAPI.XAI_RESPONSE]
    auth: AIProviderAPIKeyAuth
    url: str | None = None
    kind: Literal[AIProviderKind.XAI] = AIProviderKind.XAI


AIProviderDraft: TypeAlias = (
    AnthropicProviderDraft
    | BedrockProviderDraft
    | CustomProviderDraft
    | GeminiProviderDraft
    | OpenAIProviderDraft
    | OpenRouterProviderDraft
    | XaiProviderDraft
)
"""Configuration and credentials of an AI provider, without its alias.
Caido checks the credentials with the provider before saving it."""


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateAnthropicProviderOptions(AnthropicProviderDraft):
    alias: str
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateBedrockProviderOptions(BedrockProviderDraft):
    alias: str
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateCustomProviderOptions(CustomProviderDraft):
    alias: str
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateGeminiProviderOptions(GeminiProviderDraft):
    alias: str
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOpenAIProviderOptions(OpenAIProviderDraft):
    alias: str
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOpenRouterProviderOptions(OpenRouterProviderDraft):
    alias: str
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateXaiProviderOptions(XaiProviderDraft):
    alias: str
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""


CreateAIProviderOptions: TypeAlias = (
    CreateAnthropicProviderOptions
    | CreateBedrockProviderOptions
    | CreateCustomProviderOptions
    | CreateGeminiProviderOptions
    | CreateOpenAIProviderOptions
    | CreateOpenRouterProviderOptions
    | CreateXaiProviderOptions
)
"""Options for creating an AI provider."""


@dataclass(frozen=True, slots=True)
class UpdateAIProviderOptions:
    """Options for updating an AI provider. Fields left out keep their current value."""

    alias: str | None = None
    """Unique name made of `a-z`, `0-9`, `-` and `_`"""
    auth: AIProviderAuth | None = None
    """Bedrock providers take AWS auth, which also sets their region"""
    api: AIProviderAPI | None = None
    """Only used by OpenAI, xAI and custom providers"""
    url: str | None = None


class AIModelSource(StrEnum):
    """Where an AI model comes from."""

    CATALOG = "CATALOG"
    CUSTOM = "CUSTOM"


class AIModelCapabilitySupport(StrEnum):
    """Whether a model supports a capability."""

    SUPPORTED = "SUPPORTED"
    UNKNOWN = "UNKNOWN"
    UNSUPPORTED = "UNSUPPORTED"


class AIReasoningEffort(StrEnum):
    """Reasoning effort a model accepts."""

    MINIMAL = "MINIMAL"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    XHIGH = "XHIGH"
    MAX = "MAX"


@dataclass(frozen=True, slots=True)
class AIModelCapabilities:
    compaction: AIModelCapabilitySupport
    reasoning: AIModelCapabilitySupport
    structured_output: AIModelCapabilitySupport
    temperature: AIModelCapabilitySupport
    tool_calling: AIModelCapabilitySupport


@dataclass(frozen=True, slots=True)
class AIModelLimits:
    """Token limits of a model."""

    context: int | None = None
    output: int | None = None


@dataclass(frozen=True, slots=True)
class _AIModelFields:
    provider_id: Id
    name: str
    display_name: str
    capabilities: AIModelCapabilities
    limits: AIModelLimits | None
    reasoning_efforts: list[AIReasoningEffort]


@dataclass(frozen=True, slots=True)
class AICatalogModel(_AIModelFields):
    """Model listed by the provider itself. It cannot be updated or deleted."""

    source: Literal[AIModelSource.CATALOG] = AIModelSource.CATALOG


@dataclass(frozen=True, slots=True)
class AICustomModel(_AIModelFields):
    """Model added to a provider by a user."""

    id: Id
    source: Literal[AIModelSource.CUSTOM] = AIModelSource.CUSTOM


AIModel: TypeAlias = AICatalogModel | AICustomModel


@dataclass(frozen=True, slots=True)
class ListAIModelsOptions:
    """Options for listing AI models."""

    provider_id: IdLike | None = None
    """Only list the models of this provider"""


@dataclass(frozen=True, slots=True)
class CreateAIModelOptions:
    """Options for adding a custom model to a provider."""

    provider_id: IdLike
    name: str
    """Model name sent to the provider"""
    display_name: str
    capabilities: AIModelCapabilities
    limits: AIModelLimits | None = None
    reasoning_efforts: list[AIReasoningEffort] | None = None


@dataclass(frozen=True, slots=True)
class UpdateAIModelOptions:
    """Options for updating a custom model. Fields left out keep their current value."""

    display_name: str | None = None
    capabilities: AIModelCapabilities | None = None
    limits: AIModelLimits | None = None
    reasoning_efforts: list[AIReasoningEffort] | None = None
