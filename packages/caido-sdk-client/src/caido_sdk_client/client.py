"""Top-level SDK client composed of lower-level and high-level APIs."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from caido_sdk_client.auth import AuthManager, AuthOptions
from caido_sdk_client.errors import InstanceNotReadyError, UnsupportedVersionError
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.logger import ConsoleLogger, Logger
from caido_sdk_client.options import AppInfo
from caido_sdk_client.rest import RestClient
from caido_sdk_client.sdks import (
    AISDK,
    DNSRewriteSDK,
    DNSUpstreamSDK,
    EnvironmentSDK,
    FilterSDK,
    FindingSDK,
    HostedFileSDK,
    InstanceSDK,
    PluginSDK,
    ProjectSDK,
    ReplaySDK,
    RequestSDK,
    ScopeSDK,
    TaskSDK,
    UserSDK,
    WorkflowSDK,
)
from caido_sdk_client.types.versioned import TransportVersion
from caido_sdk_client.user_agent import build_user_agent
from caido_sdk_client.utils import sleep
from caido_sdk_client.version import Version


@dataclass(frozen=True, slots=True)
class ReadyOptions:
    """Options for the ready() method."""

    interval: int = 5000
    """Interval between health checks in milliseconds."""

    retries: int = 5
    """Maximum number of retries before giving up."""

    timeout: int = 5000
    """Per-request timeout in milliseconds."""


@dataclass(frozen=True, slots=True)
class ConnectOptions:
    """Options for the connect() method."""

    ready: ReadyOptions | bool = True
    """Whether to wait for the instance to be ready after authentication.
    If True, uses default ready options.
    If False, skips the ready check.
    If a ReadyOptions object, uses those options for the ready check.
    """


@dataclass(frozen=True, slots=True)
class Health:
    """Health status of a Caido instance."""

    name: str
    version: str
    ready: bool


class Client:
    """Client for interacting with a Caido instance."""

    graphql: GraphQLClient
    rest: RestClient
    version: Version
    ai: AISDK
    dns_rewrite: DNSRewriteSDK
    dns_upstream: DNSUpstreamSDK
    user: UserSDK
    plugin: PluginSDK
    project: ProjectSDK
    environment: EnvironmentSDK
    filter: FilterSDK
    findings: FindingSDK
    hosted_file: HostedFileSDK
    instance: InstanceSDK
    replay: ReplaySDK
    request: RequestSDK
    scope: ScopeSDK
    task: TaskSDK
    workflow: WorkflowSDK

    def __init__(
        self,
        url: str,
        *,
        auth: AuthOptions | None = None,
        headers: Mapping[str, str] | None = None,
        timeout_ms: int | None = None,
        logger: Logger | None = None,
        version: Version | None = None,
        app: AppInfo | None = None,
    ) -> None:
        """Create a client.

        Args:
            url: URL of the Caido instance.
            auth: How to authenticate. Without it, `connect()` starts the
                authentication flow.
            headers: Extra headers sent with every GraphQL request over HTTP.
            timeout_ms: Per-request timeout in milliseconds.
            logger: Receives the SDK logs. Defaults to the console.
            version: Version of the instance, when already known. Defaults to
                reading `/health`.
            app: Identifies your application to the Caido instance. Sent at the
                start of the `User-Agent` header, before the SDK's own name and
                version. Example: `AppInfo(name="my-tool", version="1.2.0")`.
        """
        self._url = url.rstrip("/")
        self._logger = logger or ConsoleLogger()
        user_agent = build_user_agent(app)
        self._auth = AuthManager(
            instance_url=self._url,
            logger=self._logger,
            auth_options=auth,
            user_agent=user_agent,
        )
        self.graphql = GraphQLClient(
            url,
            self._auth,
            headers=headers,
            timeout_ms=timeout_ms,
            user_agent=user_agent,
        )
        self.rest = RestClient(
            self._url,
            self._auth,
            self._logger,
            timeout_ms=timeout_ms,
            user_agent=user_agent,
        )
        self.version = version or Version.lazy(self.rest)
        self.user = UserSDK(self.graphql)
        self.plugin = PluginSDK(self.graphql, self.rest)
        self.project = ProjectSDK(self.graphql)
        self.environment = EnvironmentSDK(self.graphql)
        self.filter = FilterSDK(self.graphql)
        self.dns_upstream = DNSUpstreamSDK(self.graphql)
        self.dns_rewrite = DNSRewriteSDK(self.graphql)
        self.findings = FindingSDK(self.graphql)
        self.hosted_file = HostedFileSDK(self.graphql)
        self.instance = InstanceSDK(self.graphql)
        self.request = RequestSDK(self.graphql)
        self.scope = ScopeSDK(self.graphql)
        self.task = TaskSDK(self.graphql)
        self.replay = ReplaySDK(self.graphql, self.task)
        self.workflow = WorkflowSDK(self.graphql)
        self.ai = AISDK(self.graphql)

    async def __aenter__(self) -> Client:
        return self

    async def __aexit__(
        self,
        exc_type: object,
        exc_val: object,
        exc_tb: object,
    ) -> None:
        return None

    async def aclose(self) -> None:
        """Close the client (no-op for now)."""
        return None

    async def connect(self, options: ConnectOptions | None = None) -> None:
        """Connect to the Caido instance.

        This must be called before making any API requests.
        It will wait for the instance to be ready and then authenticate.

        Raises:
            UnsupportedVersionError: If the instance runs a Caido version older than 0.59.1.
        """
        ready_option = options.ready if options is not None else True
        if ready_option is not False:
            await self.ready(
                ready_option if isinstance(ready_option, ReadyOptions) else None
            )

        if not await self.version.gte(TransportVersion.V0_59_1.value):
            raise UnsupportedVersionError(
                await self.version.get(),
                TransportVersion.V0_59_1.value,
            )

        await self._auth.authenticate()

    async def health(self, *, timeout: int | None = None) -> Health:
        """Check the health status of the Caido instance.

        Pings the /health endpoint and returns instance metadata.
        """
        data = await self.rest.get("/health", timeout_ms=timeout)
        return Health(
            name=data["name"],
            version=data["version"],
            ready=data["ready"],
        )

    async def ready(self, options: ReadyOptions | None = None) -> None:
        """Wait for the Caido instance to be ready.

        Polls the health endpoint until the instance reports ready,
        or raises InstanceNotReadyError after exhausting retries.
        """
        opts = options or ReadyOptions()
        interval = opts.interval
        max_retries = opts.retries
        timeout = opts.timeout

        attempts = 0

        async def check_health() -> bool:
            try:
                result = await self.health(timeout=timeout)
                return result.ready
            except Exception:
                return False

        while attempts < max_retries:
            is_ready = await check_health()
            if is_ready:
                return

            attempts += 1
            if attempts < max_retries:
                await sleep(interval)

        raise InstanceNotReadyError(max_retries)
