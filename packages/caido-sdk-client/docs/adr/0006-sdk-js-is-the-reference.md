# sdk-js is the reference implementation

`caido-sdk-client` is a port of `@caido/sdk-client` from [caido/sdk-js](https://github.com/caido/sdk-js/tree/main/packages/sdk-client). sdk-js is designed and reviewed first; sdk-py follows it. Both packages must offer the same features, support the same Caido releases and behave the same way, so customers get the same support level from either.

## Rules for contributors and agents

1. **Read the sdk-js file before writing the Python one.** Port its logic, branches, operation order and error handling as they are. Do not redesign while porting.
2. **Mirror the layout.** Each `src/<path>/<name>.ts` maps to `src/caido_sdk_client/<path>/<name>.py` in snake_case. `index.ts` maps to `__init__.py`. The full table is in `.cursor/rules/sdk-port.mdc`.
3. **Keep names.** Classes, methods, options and fields keep their sdk-js names, converted to snake_case for functions, methods and fields.
4. **GraphQL documents are copied unchanged.**
5. **Port the tests with the feature.** Every sdk-js test for a ported feature gets a Python counterpart.
6. **Port in the sdk-js PR order.** One sdk-js change becomes one sdk-py PR, so reviewers can compare them side by side.
7. **Deviate only where Python or its libraries force it,** and record the deviation in the table below in the same PR.
8. **Breaking changes follow sdk-js.** When sdk-js deprecates an API, sdk-py deprecates it the same way with `typing_extensions.deprecated` (Python 3.12 has no `warnings.deprecated`), and removes it in the same release sdk-js does.
9. **The changelog names the mirrored sdk-js version** for every sdk-py release.

## Known deviations

| sdk-js | sdk-py | Reason |
|---|---|---|
| `graphql/exchanges/*` (urql) | `graphql/client.py` on `gql` | sdk-py uses `gql`, which has no exchange pipeline. |
| `auth/cache/localstorage.ts` | not ported | There is no browser storage in Python. |
| `errors/from.ts` | `errors/from_error.py` | `from` is a Python keyword. |
| `@caido/schema-proxy` on npm | `caido-schema-proxy` on PyPI | Each ecosystem has its own package. |
| `utils/fetch.ts` (`withUserAgent`) | `AuthManager` passes `headers` to `AuthClientOptions` | Python has no custom `fetch` option to wrap; `caido-server-auth` takes headers instead. |
| `graphql/webSocket.ts` | `headers` on `WebsocketsTransport` in `graphql/client.py` | The `websockets` library accepts handshake headers directly. |
| `detectRuntime` in `userAgent.ts` (node, bun, deno) | `detect_runtime` in `user_agent.py` (`sys.implementation`, e.g. `cpython/3.13.1`) | The runtime is Python. |
| Enum members in PascalCase (e.g. `AIProviderAPI.OpenAIResponse`) | Enum members in UPPER_CASE (e.g. `AIProviderAPI.OPENAI_RESPONSE`), SDK-wide | Python enum members are constants, and PEP 8 names constants in upper case. |
| Fields left `undefined` are dropped from update inputs | `_omit_none` in `sdks/ai.py` drops `None` fields from update inputs | Python has no `undefined`, and the API reads `null` as "clear" for some fields. |
| `AIProviderAWSAuth` is an inline union of two object shapes | `AIProviderAWSCredentialsAuth` and `AIProviderAWSProfileAuth`, joined by the `AIProviderAWSAuth` alias | Each variant needs a named dataclass in Python. |
| `CustomProviderDraft.api` uses `Exclude<...>` to drop `Bedrock` and `ChatGPTResponse` | `api: AIProviderAPI`, checked at runtime by `_to_custom_api` | Python typing cannot exclude enum members from a type. |
| `provider.create` and `provider.test` take a discriminated union | They take the union, with no per-variant `@overload` | Every variant returns `AIProvider`, so overloads would narrow nothing (ADR 0003 rule 3). |
| `ReplayPreprocessor`, `ReplayRequestSource` and `PipelineStrategyOptions` are inline unions of object shapes | One named dataclass per variant (`ReplayPrefixPreprocessor`, `ReplayRequestSourceRaw`, `PipelineStrategySequentialOptions`, ...), joined by the union alias | Each variant needs a named dataclass in Python. |
| `ReplayEntryOfKind<K>` narrows entries by `kind` | `replay.entry.get()` has one `@overload` per `ReplaySessionKind`; `ReplaySessionEntriesListBuilder` and `ReplayTask` are generic on the entry class and check it with `isinstance` | Python typing cannot map an enum member to a class. |
| `ReplaySessionUnknown` and `ReplayEntryUnknown` carry the shared fields (`id`, `name`, ...) | They carry only `kind` and `typename`; `task.list()` and `task.finished()` skip tasks of unknown kinds | turms catch-all models for unknown types keep only `__typename`. |
| `mapToPipelineStrategy` and `mapToReplayWsMessage` return `undefined` for a strategy or message format the SDK does not know | A strategy or format added in a later Caido fails validation, so `ReplaySessionPipelineSettings.strategy` is never `None` | turms generates no catch-all model for a GraphQL union and closed enums for GraphQL enums. |
| `utils/optional.ts` (`isPresent`, `isAbsent`) | `is None` and `is not None` | Python has one absent value. |
| `client.health()` takes no options | `client.health(*, timeout=None)` | sdk-py released the `timeout` argument before this port; removing it would break callers. |
| `callFunction` and `subscribeEvent` take an input object or a name, typed by `PluginPackageSpec` | `call_function(name, *, manifest_id, arguments)` and `subscribe_event(name, *, manifest_id)`, untyped JSON | Keyword arguments replace the input object; Python has no counterpart to the `PluginPackageSpec` mapped types. |
| `CreateRequestOptions` has `response`, and `request.create()` always sends `isTls: false` | `CreateRequestOptions` has `is_tls` and no `response` | sdk-js never sends `response` and stores HTTPS requests as HTTP. Remove this row once sdk-js is fixed. |
| An AI provider `kind`, `api` or `authStatus` added in a later Caido is passed through as a string | Listing or reading such a provider raises a pydantic validation error | turms generates closed enums, and the generated models validate every response. |

## Considered options

- **Design the Python API independently.** Rejected: the two SDKs would drift, and customers would need different docs for the same Caido feature.
- **Generate sdk-py from sdk-js.** Rejected: the languages differ too much in typing, async and packaging for a generator to stay readable.

## Consequences

- A feature reaches sdk-py after sdk-js, not before.
- Reviewers can check a PR by opening the matching sdk-js change next to it.
