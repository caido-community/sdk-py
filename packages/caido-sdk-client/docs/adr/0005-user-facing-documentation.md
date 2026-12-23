# Docstrings address users, not maintainers

A docstring on a public SDK symbol tells a caller what to pass and what comes back. Schema history, transport forks and the reasons behind an implementation belong in code comments, ADRs or the changelog.

This is sdk-js [ADR 0005](https://github.com/caido/sdk-js/blob/main/packages/sdk-client/docs/adr/0005-user-facing-documentation.md) applied to Python docstrings.

## Rules for contributors and agents

1. **Record availability as `Added in: Caido vX.Y.Z`** on its own line, when the symbol needs a newer Caido than the oldest supported release. Keep it after that release is dropped.
2. **No release history in docstrings.** The caller needs the version the feature appeared in, not which releases renamed what.
3. **Document arguments and the result** when they are not obvious, with `Args:`, `Returns:` and `Raises:` sections. Add an `Example:` where a call is worth seeing.
4. **Document per-option behavior on the field,** with an attribute docstring under the dataclass field, not in the method docstring.
5. **Use the same wording as sdk-js** for the same symbol, so both references read alike.
6. **Explain implementation choices in a `#` comment** next to the code that needs it, and only what a reader cannot infer.

## Consequences

- The generated reference reads as an API reference, not a changelog.
- When a fork is dropped, docstrings stay correct, because `Added in:` never changes.
