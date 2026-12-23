"""Conversion helpers for instance-settings GraphQL fragments."""

from __future__ import annotations

from caido_sdk_client.graphql.__generated__.schema import InstanceSettingsFull
from caido_sdk_client.types.instance_settings import (
    AnalyticsSettings,
    InstanceSettings,
    OnboardingSettings,
)


def map_to_instance_settings(data: InstanceSettingsFull) -> InstanceSettings:
    """Convert an InstanceSettingsFull fragment into the public InstanceSettings type."""
    return InstanceSettings(
        analytics=_map_to_analytics_settings(data),
        onboarding=_map_to_onboarding_settings(data),
    )


def _map_to_analytics_settings(data: InstanceSettingsFull) -> AnalyticsSettings:
    a = data.analytic
    return AnalyticsSettings(enabled=a.enabled, cloud=a.cloud, local=a.local)


def _map_to_onboarding_settings(data: InstanceSettingsFull) -> OnboardingSettings:
    o = data.onboarding
    return OnboardingSettings(analytic=o.analytic)
