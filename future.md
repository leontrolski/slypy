- Do we support `type Foo[T] = tuple[T, T]` style generics? Do we need `TypeAliasSpecialized`? Can we just use `Specialized`?
-----
- Once we have overloads, we can fill in `Tuple.__getitem__(N)` in `_update_tuple_methods`.
- Is there a useful `GetItem` - or is it a method call on "__getitem__"?
- For that matter, should `Getattr` just be a method call thing, or is it special? It should support `__getattr__` at least.
-------
- Python metaclasses, do we even care other than Protocols?
- Modules
- `ABC`s
- `Final` + `final` + `override`
- `Intersection`
- Start adding extra types related to type checking
    - calling functions
    - calling generics (AKA `Specialize[T, args]`)
    - list comprehensions
    - `AlwaysTruthy` or whatever ty has + splitting for bools
    - etc
- `FUTURE`
--------
look properly at solve.py - start with just an LLM refactor
think about conrete.py at the same time.
----------
Remove any unused code
-----




_Do this again:_

Do any "deep" simplifications we can make (things like `30b7aa00560384dc5355b1`) - that is to say reconfigurations that make things substantively simpler, not puny refactors.

Ideally only make changes to concrete, specialized, solve. But really focus on concrete.

I really like the interfaces of concrete - they make sense to a dev's view of the typechecker, it's just that concrete internally is super complicated.

Again, these are great from a consumer's perspective:
concrete
concrete_dict
as_class
as_callable
as_literal_union
----
Consider `check.py` and the tests `tests/check/` - are there high level oversights/bugs? Forget missing features like function overloads etc (these are in the `README`/`future`). I'm more thinking things there the current model in `metatypes.py` breaks down (for example the current setup with typing unbound methods and such was pretty finicity, but I think usefully correct). Add anything you think of as a series of xfailing tests in `tests/check/bad_modelling/` and we'll come back to them later. Add good, but consise commentry to tests in there, don't update any other files. Pay special attention to cases where `concrete.py` isn't modelling things correctly.

It might be worth looking at https://github.com/python/typing/tree/main/conformance - at some point we're going to try port these, for now just any glaring problems (bar things we know we haven't implemented).

Having done that, including all the known things in the README (overloaded functions etc), list all the _expressions_ we can't typecheck. Keep it consise.
-------
Check once more the everything lines up wth mypy "tests". Where possible, make all the tests take the same shape as `test_basics.py`.
