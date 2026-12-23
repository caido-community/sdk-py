# One method, many interfaces

When an SDK operation has variants, it is one method with overloaded signatures, picked by the options type. It is not one method per variant.

This is sdk-js [ADR 0003](https://github.com/caido/sdk-js/blob/main/packages/sdk-client/docs/adr/0003-one-method-many-interfaces.md) applied to Python, where overloads come from `typing.overload`.

## Rules for contributors and agents

1. **Overload, do not multiply methods.** Write one `create(options)`, never `create()`, `create_pipeline()` and `create_ws()`. The method names match sdk-js.
2. **Use the variant field the schema already has.** Each variant has its own frozen options dataclass with a `kind` (or `source`, `strategy`) field typed as a single `Literal` or enum member.
3. **One `@overload` per variant.** Each overload takes one options type and returns one result type, so a type checker narrows the result from the argument.
4. **The implementation signature takes the union** of the options types and returns the union of the results. Add a final overload that takes the union when callers can hold a value whose variant is not known in advance.
5. **Dispatch once.** One `match` on the options at the top of the body, with one class pattern per variant so the type checker narrows each branch. Per-variant work goes in private methods.

```python
@overload
async def create(self, options: CreateReplaySessionHttpOptions) -> ReplaySessionHttp: ...
@overload
async def create(self, options: CreateReplaySessionWsOptions) -> ReplaySessionWs: ...
async def create(self, options: CreateReplaySessionOptions) -> ReplaySession:
    match options:
        case CreateReplaySessionHttpOptions():
            return await self._create_http(options)
        case CreateReplaySessionWsOptions():
            return await self._create_ws(options)
```

## Consequences

- Adding a variant adds an options type, an overload and a `case`, not a new public method.
- A variant the connected Caido cannot serve fails inside that one method.
