# Changelog

All notable changes to `caido-sdk-client` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Each release names the [`@caido/sdk-client`](https://github.com/caido/sdk-js/tree/main/packages/sdk-client) version it mirrors. Releases before 0.4.0 predate this file.

## [0.4.0] - 2026-12-24

Mirrors `@caido/sdk-client` 0.6.0.

### Breaking Changes

- Caido 0.59.1 is the oldest supported release. `client.connect()` raises `UnsupportedVersionError` on older instances.
- The replay namespaces are singular: `client.replay.sessions`, `client.replay.entries` and `client.replay.collections` are now `client.replay.session`, `client.replay.entry` and `client.replay.collection`.
- `client.replay.session.create()` takes one options class per kind: `CreateReplaySessionHttpOptions`, `CreateReplaySessionWsOptions` or `CreateReplaySessionPipelineOptions`. A request is `ReplayRequestSourceRaw` or `ReplayRequestSourceId`. Pipelines take `requests` and an optional `strategy`.
- `ReplaySession` and `ReplayEntry` are replaced by one class per kind: `ReplaySessionHttp`, `ReplaySessionWs` and `ReplaySessionPipeline`, and `ReplayEntryHttp`, `ReplayEntryWs` and `ReplayEntryPipeline`. Narrow `AnyReplaySession` and `AnyReplayEntry` with `kind` or `isinstance`.
- `client.replay.entry.get(id, kind)` takes the session kind, and returns `None` for an entry of another kind.
- `ReplaySession.set_active_entry()` is removed. Use `client.replay.session.set_active_entry(id, entry_id)`.
- Placeholders in `ReplaySendOptions` use the SDK `ReplayPlaceholder` type, with one dataclass per preprocessor.
- `InstanceSettings.ai` and `AISettings` are removed, and `client.instance.settings.set_ai()` raises, because Caido 0.59.0 removed AI settings from instance settings. Use `client.ai.provider`.
- `CreateReplaySessionPipelineOptions` requires `requests`.
- `PluginPackage` takes the plugin event bus in its constructor.
- An empty raw value, such as an empty workflow output, is `b""` instead of `None`.
- `TaskStatus`, `ProjectStatus`, `HostedFileStatus`, `WorkflowKind` and `EnvironmentVariableKind` are SDK enums instead of generated ones. Their values do not change.
- Dates read from millisecond timestamps (requests, findings, replay entries and WebSocket messages) are timezone-aware UTC instead of naive local time.

### Added

- `client.ai.provider` lists, gets, creates, updates, tests and deletes AI providers. Credentials go in one `auth` field: an API key, or AWS credentials with a region for Bedrock. `AIUserError` reports why a provider rejected a request.
- `client.ai.model` lists the models of every provider or of one provider, and creates, updates and deletes custom models.
- `ReplaySessionHttp.send(request=None, options=None)` sends a `ReplayHttpRequestInput` and returns its entry with the response. Without a request, it sends what the session holds. `start()` returns a `ReplayTask` to `wait()` on later. Once `wait()` returns, `status` says how the task ended and `error` holds the entry's error message.
- `ReplaySessionWs.send(request=None)` opens the WebSocket and returns a `ReplayWsTask` with `send_message()`, a live `messages()` iterator and `close()`. `ReplayEntryWs.messages()` returns the message history.
- `ReplaySessionPipeline.send(requests=None)` sends requests together and returns a `ReplayEntryPipeline` with one HTTP entry per request, in order.
- `entries()` on each session kind returns entries of that kind.
- `ReplaySessionUnknown` and `ReplayEntryUnknown` stand for session and entry kinds that this version of the SDK does not know.
- `ReplaySessionKind`, `PipelineStrategy`, `PipelineFailureBehavior`, `ReplayWsMessageDirection`, `ReplayWsMessageFormat`, `AIProviderAuthKind` and `RequestSource` enums.
- `client.request.create()` creates a request.
- `PluginPackage.subscribe_event()` streams events a plugin backend sends.
- The client sends a descriptive `User-Agent` on every request. Pass `app=AppInfo(name, version)` to `Client` to add your application to it.

### Deprecated

- `client.replay.send()`. Create a session with `client.replay.session.create()` and call `send()` on it. Read `entry.error` instead of the result's `error`.

### Fixed

- `client.dns_rewrite.create()` used GraphQL type names that current Caido releases do not define.
- Several GraphQL operations running at the same time, such as a WebSocket message stream next to a task wait, no longer fail with `TransportAlreadyConnected`.
- A timeout under one second, such as `Client(url, timeout_ms=500)`, is applied instead of disabling the timeout.
