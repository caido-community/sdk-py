# SDKs are injected, never constructed in a method

SDK classes are created once, in constructors, and passed down. No method body constructs an SDK.

This is sdk-js [ADR 0004](https://github.com/caido/sdk-js/blob/main/packages/sdk-client/docs/adr/0004-sdks-are-injected-not-constructed.md), unchanged.

## Rules for contributors and agents

1. **Build the graph at the root.** `Client` creates the top-level SDKs, and each top-level SDK creates its sub-SDKs. `ReplaySDK` owns the single `ReplayEntrySDK` and the single `ReplaySessionSDK`.
2. **Entities keep a reference to the SDK that produced them.** A `ReplaySession` receives its `ReplaySessionSDK` and delegates to it.
3. **Never construct an SDK inside a method.** A fresh SDK duplicates transport state and hides its dependencies from the constructor.
4. **Optional constructor parameters are not an escape hatch.** `entry_sdk: ReplayEntrySDK | None = None` with an `or ReplayEntrySDK(...)` fallback is the same problem. Make the dependency required.
5. **Only hold the clients you call.** A class that only maps a fragment into fields holds no `GraphQLClient`. A handle that makes further calls does.

## Consequences

- A new dependency is a new constructor parameter, so its cost shows in the diff.
- Entities are cheap to create, because they share the wiring of the SDK that produced them.
