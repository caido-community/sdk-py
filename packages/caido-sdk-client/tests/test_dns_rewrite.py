"""Tests for the DNS Rewrite SDK."""

from __future__ import annotations

from caido_sdk_client import Client
from caido_sdk_client.types import CreateDNSRewriteOptions, DNSIPResolver


async def test_create_dns_rewrite_resolving_to_ip(caido: Client) -> None:
    """Create a DNS rewrite resolving to an IP."""
    rewrite = await caido.dns_rewrite.create(
        CreateDNSRewriteOptions(
            allowlist=["example.com"],
            denylist=[],
            resolution=DNSIPResolver(ip="127.0.0.1"),
        )
    )

    assert rewrite.allowlist == ["example.com"]
    assert rewrite.resolution == DNSIPResolver(ip="127.0.0.1")
