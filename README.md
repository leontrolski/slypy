# Aims

`slypy` aims to be a useful typechecker like mypy or ty, but with ergonomic access to the interals:

- Nice, serializable types for types.
- Introspect the types of values at runtime.
- Get the types of AST nodes at typechecktime.
- Implementation readable by mere mortals.

All this should make it much easier to write things like:

## Better types for types

Example: tool that checks for backwards compatibility of APIs.

- `dump(current_interface, "interface_v1_2_3.json")`
- `test_backwards_compatible(load("interface_v1_2_3.json"), current_interface)`

Example: write a [compiled subset-of-Python lang](https://github.com/spylang/spy).

- `ast_with_types = parse_and_typecheck(file)`
- `compile(ast_with_types)`

## Runtime

Example: write a [Pydantic](https://pydantic.dev/)-like thing.
Example: write a [django-template-typer](https://github.com/leontrolski/django-template-typer)-like thing.

## Typechecktime

Example: write a _nice_ Django/SQLAlchemy typechecker plugin.
Example: write a Polars/Pandas typechecker plugin.


# Design

`slypy` is a subset of a full typechecker like `mypy`.

Whereas `mypy`'s model is:

```
python-source -[mypy]-> type-error-messages
```

`slypy` aims to be more modular, and eventually be a dependency of a full typechecker (`frypy`) such that you can use it either like:

```
runtime-types -[slypy.runtime]-> mypy.metatypes -[slypy]-> slypy.NotIsSubType
```

Or in a traditional manner:

```
python-source -[frypy]-> (mypy.metatypes + frypy.ast) -[slypy]-> slypy.NotIsSubType -> type-error-messages
```

# TODO

- Can these just be plugin-y things?
    - `dataclass_transform` + `dataclass.field(...)` - see lazydataclasses. Test this by comparing to runtime.
    - `NamedTuple`
    - `functools.partial`
- Are there any really quick performance wins (`slots`? quicker `is_instance`?)?
    - Should `concrete()` be lazier in some way? probably OK given the caching is a layer higher.
- `self` as the first of `*args: *Ts`
- Think about registry caching.
- Put everything in `slypy`
    - Move everything into `/runtime/`
    - Move tests into `tests/runtime/`
    - Move `frypy` into `/typechecktime/`
    - Rename from `slypy` to ???
- Start on typechecktime
- See https://github.com/python/typing/tree/main/conformance and markdown tests from `ty`
- Document the model and the public functions.
- Switch to a real typeshed.
- Convert the tests such that they all operate at a high level, no dependency on the internals.
- 3.15
    - `TypeVarTuple` has its own bound, variance, default
    - `disjoint_base`
    - `TypeForm`
- Some decorator to mark a type as existing eg. in the `__all__` of a parent module. To allow types to get moved around within modules.

# LLM disclaimer

Development has been heavily LLM-assisted, but not _vibe_-coded. For every change, the code has been looked at in detail and refactored. Exceptions:

- Most of the test cases themselves, although they have been separately checked to line up with the mypy examples, so should be solid.
- `solve.py` is currently entirely LLM-ed and needs attention.
- Ditto `_bind_weird_self()`

# Development

```shell
uv init --lib --package --build-backend uv --no-pin-python
uv add --dev mypy pytest ruff
uv run mypy src tests
uv run ruff format && uv run ruff check --fix && echo "ruff  ✅"
uv run pytest
```
