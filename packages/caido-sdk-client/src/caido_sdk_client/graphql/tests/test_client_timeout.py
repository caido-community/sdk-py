"""Tests for GraphQLClient default timeouts."""

from __future__ import annotations

from unittest.mock import MagicMock

from gql.transport.aiohttp import AIOHTTPTransport
from gql.transport.websockets import WebsocketsTransport

from caido_sdk_client.graphql.client import GraphQLClient


def _make_auth_mock() -> MagicMock:
    auth = MagicMock()
    auth.get_access_token.return_value = None
    return auth


def _http_timeout(client: GraphQLClient) -> float | None:
    transport = client._create_http_client().transport
    assert isinstance(transport, AIOHTTPTransport)
    assert transport.client_session_args is not None
    return transport.client_session_args["timeout"].total


def _ws_connect_timeout(client: GraphQLClient) -> float | None:
    transport = client._create_ws_client().transport
    assert isinstance(transport, WebsocketsTransport)
    return transport.connect_timeout


def test_graphql_client_default_timeout_is_30_seconds() -> None:
    client = GraphQLClient("http://localhost:8080", _make_auth_mock())
    assert client._timeout_seconds == 30


def test_graphql_client_custom_timeout_ms() -> None:
    client = GraphQLClient("http://localhost:8080", _make_auth_mock(), timeout_ms=10000)
    assert client._timeout_seconds == 10


def test_graphql_client_http_transport_uses_timeout() -> None:
    client = GraphQLClient("http://localhost:8080", _make_auth_mock(), timeout_ms=5000)
    assert _http_timeout(client) == 5


def test_graphql_client_http_transport_uses_default_timeout() -> None:
    client = GraphQLClient("http://localhost:8080", _make_auth_mock())
    assert _http_timeout(client) == 30


def test_graphql_client_ws_transport_uses_connect_timeout() -> None:
    client = GraphQLClient("http://localhost:8080", _make_auth_mock(), timeout_ms=15000)
    assert _ws_connect_timeout(client) == 15


def test_graphql_client_ws_transport_default_connect_timeout() -> None:
    client = GraphQLClient("http://localhost:8080", _make_auth_mock())
    assert _ws_connect_timeout(client) == 30


def test_graphql_client_keeps_sub_second_timeout() -> None:
    client = GraphQLClient("http://localhost:8080", _make_auth_mock(), timeout_ms=500)
    assert _http_timeout(client) == 0.5
    assert _ws_connect_timeout(client) == 0.5
