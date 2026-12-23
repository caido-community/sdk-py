"""Tests for the Instance SDK."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
from caido_sdk_client import Client
from caido_sdk_client.types import (
    InstanceSettings,
    SetAISettingsInput,
    SetAnalyticsSettingsInput,
    SetOnboardingSettingsInput,
)


@pytest.fixture
async def original_instance_settings(
    caido: Client,
) -> AsyncGenerator[InstanceSettings, None]:
    """Capture current instance settings and restore them after the test."""
    original = await caido.instance.settings.get()
    yield original
    # Restore analytics and onboarding
    await caido.instance.settings.set_analytics(
        SetAnalyticsSettingsInput(enabled=original.analytics.local)
    )
    await caido.instance.settings.set_onboarding(
        SetOnboardingSettingsInput(analytic=original.onboarding.analytic)
    )


# `enabled` is `local and cloud`, so only `local` reflects this write.
@pytest.mark.usefixtures("original_instance_settings")
async def test_read_and_update_instance_settings(caido: Client) -> None:
    """Read and update instance settings (analytics and onboarding)."""
    original = await caido.instance.settings.get()
    assert isinstance(original.analytics.local, bool)
    assert isinstance(original.onboarding.analytic, bool)

    next_analytics = not original.analytics.local
    next_onboarding = not original.onboarding.analytic

    analytics_updated = await caido.instance.settings.set_analytics(
        SetAnalyticsSettingsInput(enabled=next_analytics)
    )
    assert analytics_updated.analytics.local is next_analytics

    onboarding_updated = await caido.instance.settings.set_onboarding(
        SetOnboardingSettingsInput(analytic=next_onboarding)
    )
    assert onboarding_updated.onboarding.analytic is next_onboarding


async def test_set_ai_raises(caido: Client) -> None:
    """Setting AI settings raises because Caido 0.59.0 removed them."""
    with pytest.raises(ValueError, match="AI settings were removed"):
        await caido.instance.settings.set_ai(SetAISettingsInput(openai="sdk-test-key"))
