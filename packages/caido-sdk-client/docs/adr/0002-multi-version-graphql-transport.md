# Multi-version GraphQL transport

The SDK talks to Caido instances running different releases. It bundles the generated models of more than one `caido-schema-proxy` release and picks the right documents at runtime from the instance version returned by `/health`.

This is sdk-js [ADR 0002](https://github.com/caido/sdk-js/blob/main/packages/sdk-client/docs/adr/0002-multi-version-graphql-transport.md) applied to Python. The rules are the same; the build uses turms and uv instead of graphql-codegen and npm.

## Rules for contributors and agents

1. **Canonical transport lives in `transport/latest/`.** Its `documents/` are identical to sdk-js `transport/latest/documents/`, and `__generated__/` is produced from them. Every operation uses it by default.
2. **Overrides are additive.** When an operation's shape differs on an older supported release, add `transport/v0_XX_Y/documents/<op>.graphql` and a turms project for it in `graphql.config.yaml`. Python package names cannot contain dots, so the folder is `v0_59_1`, not `v0.59.1`.
3. **Additive input fields do not need an override.** Pass the new optional field from the canonical document. Older instances ignore it.
4. **Branch with `await version.gte(TransportVersion.V0_XX_Y)`.** The canonical path is the `if` branch at the threshold that introduced it, and the older transport is the `else` branch. Use plain `if`/`else`, never a computed schema name.
5. **`TransportVersion` names bundled forks with full semver.** It is a `str` enum whose keys match sdk-js (`V0_59_1 = "0.59.1"`). No `latest` member and no short aliases.
6. **Wrap fork-specific fragments in `Versioned`.** Call sites pass `versioned(TransportVersion.X, fragment)` to entity constructors, which branch on `fragment.version`.
7. **One `GraphQLClient` and one `RestClient`** are shared by the client and every SDK. They are not forked per version.
8. **Public types do not vary by instance version.** A field that only newer instances fill is optional, and its docstring says `Added in: Caido vX.Y.Z` (see ADR 0005).
9. **REST is single-version.** `/health` is parsed by hand and is not forked.
10. **Support window.** sdk-py supports the same Caido releases as the sdk-js version it mirrors. The oldest `TransportVersion` member is the oldest supported release, and `Client.connect()` raises `UnsupportedVersionError` below it. A pre-release counts as its release (`0.60.0-rc.1` satisfies `0.60.0`). The `sdk-client-tests.yml` matrix tests the last patch of every supported minor. When sdk-js drops a minor, sdk-py drops it with its fork, its `TransportVersion` member and its matrix entry.

## Build

- Each schema is a uv dependency group in `packages/caido-sdk-client/pyproject.toml` (for example `schema-latest`), pinned to a `caido-schema-proxy` release from PyPI. Groups are declared as conflicting so only one is installed at a time.
- Pin an override group to the last patch of its minor, and check it against `proxy-backend`'s `schema.graphql` at that tag first. Some `caido-schema-proxy` versions do not match the Caido image with the same tag: the `0.58.0` package still lists `CreateRequestInput.alteration`, which the `0.58.0` server rejects.
- `mise run generate` copies each group's `schema.graphql` and runs `turms gen <project>` for every project in `graphql.config.yaml`.
- Turms needs every fragment to be used by at least one operation in the same project, so an override project may stage shared canonical documents next to its own.
- Never edit `__generated__/`. Regenerate it.

## Consequences

- A breaking operation shape on an older release needs: a schema dependency group, an override document, a turms project, a `TransportVersion` member, a `Versioned` branch in the entity constructor, and a `gte` branch in the SDK method.
- An additive input field only needs the canonical document and the SDK input mapping.
- `Version.get()` works before `connect()`. Authenticated SDK calls need `connect()` first.
