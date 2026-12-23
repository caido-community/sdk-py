# SDK-owned types, not transport types

High-level SDK methods (`sdks/`, `types/`, `convert/`) expose types the SDK owns for every input and output. They never expose the pydantic models that turms generates. Generated models (`transport/*/__generated__/`) are internal wiring: they may appear in `sdks/` and `convert/` where the SDK calls an operation or reads a fragment, but never in `types/` or in a method signature. The low-level `client.graphql` and `client.rest` clients are intentional escape hatches and are out of scope.

This is sdk-js [ADR 0001](https://github.com/caido/sdk-js/blob/main/packages/sdk-client/docs/adr/0001-sdk-owned-types.md) applied to Python.

## Rules for contributors and agents

1. **Define SDK types in `types/`** for every input and output of a high-level method, including enums and nested shapes, even when they match the schema field for field.
2. **Data is a frozen `@dataclass`, behavior is a class.** Snapshots, option bags and return values are `@dataclass(frozen=True)`. Use a regular class only for a stateful handle with methods that make further calls, such as a task or a replay session.
3. **Enums are SDK enums.** Define them in `types/` as `str` enums. Never re-export a generated enum.
4. **Map every response in `convert/`.** Each result returned to a caller goes through a `map_to_*` function. Canonical mappers live in `transport/latest/convert/`, and `convert/` re-exports them for stable import paths.
5. **Map inputs at the boundary.** Shapes shared across methods (range, connection info) get `to_*` helpers in `convert/`. One-off mutation inputs are built inline in `sdks/`.
6. **Typed strings for identifiers.** Outputs use `Id`, `Cursor` and `Httpql` from `types/strings.py`. Inputs accept `IdLike`, `CursorLike` and `HttpqlLike`.

## Considered options

- **Reuse generated models when they match one to one.** Rejected: a schema rename or a regeneration would become a breaking change for callers.
- **Ban generated models from `sdks/` entirely.** Rejected: calling the generated operation and validating its result is how the SDK stays in step with the schema.

## Consequences

- Existing imports of generated enums in `types/` (for example `ProjectStatus` in `types/project.py`) must be replaced by SDK enums with mapping in `convert/`.
- New SDK surface starts with its types in `types/`, then the transport wiring.
