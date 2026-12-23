"""SDK for instance settings."""

from __future__ import annotations

from typing_extensions import deprecated

from caido_sdk_client.convert.instance_settings import map_to_instance_settings
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    InstanceSettings as InstanceSettingsOp,
)
from caido_sdk_client.graphql.__generated__.schema import (
    SetInstanceSettings,
)
from caido_sdk_client.types.instance_settings import (
    InstanceSettings,
    SetAISettingsInput,
    SetAnalyticsSettingsInput,
    SetInstanceSettingsInput,
    SetOnboardingSettingsInput,
)

_AI_SETTINGS_REMOVED = (
    "AI settings were removed from instance settings in Caido 0.59.0,"
    " use client.ai.provider instead"
)


def _build_raw_input(input: SetInstanceSettingsInput) -> dict:
    """Build GraphQL SetInstanceSettingsInput dict (camelCase keys)."""
    if input.analytics is not None:
        return {"analytics": {"enabled": input.analytics.enabled}}
    if input.onboarding is not None:
        return {"onboarding": {"analytic": input.onboarding.analytic}}
    raise ValueError("Invalid instance settings input: exactly one group must be set")


class InstanceSettingsSDK:
    """SDK for instance settings."""

    def __init__(self, graphql: GraphQLClient) -> None:
        self._graphql = graphql

    async def get(self) -> InstanceSettings:
        """Get current instance settings."""
        result = await self._graphql.query(InstanceSettingsOp.Meta.document)
        model = InstanceSettingsOp.model_validate(result)
        return map_to_instance_settings(model.instanceSettings)

    async def set(self, input: SetInstanceSettingsInput) -> InstanceSettings:
        """Set an instance setting group."""
        if input.ai is not None:
            raise ValueError(_AI_SETTINGS_REMOVED)
        raw = _build_raw_input(input)
        result = await self._graphql.mutation(
            SetInstanceSettings.Meta.document,
            variables={"input": raw},
        )
        model = SetInstanceSettings.model_validate(result)
        return map_to_instance_settings(model.setInstanceSettings.settings)

    @deprecated(
        "Removed in Caido 0.59.0, always raises. Use `client.ai.provider` instead."
    )
    async def set_ai(self, input: SetAISettingsInput) -> InstanceSettings:
        """Removed in Caido 0.59.0, always raises. Use `client.ai.provider` instead."""
        raise ValueError(_AI_SETTINGS_REMOVED)

    async def set_analytics(
        self,
        input: SetAnalyticsSettingsInput,
    ) -> InstanceSettings:
        """Set analytics settings."""
        return await self.set(SetInstanceSettingsInput(analytics=input))

    async def set_onboarding(
        self,
        input: SetOnboardingSettingsInput,
    ) -> InstanceSettings:
        """Set onboarding settings."""
        return await self.set(SetInstanceSettingsInput(onboarding=input))
