`TypeVarTuple` + `Unpack` + `Concatenate`. I think these aren't proper `MetaType`s, but things that can appear in certain contexts - for example, `TypeVarTuple` only makes sense as a value in `type_vars: ...`?
Ditto for `ParamSpec` + `ParamSpecArgs` + `ParamSpecKwargs`.

Note `TypeVarTuple` has its own bound=None, covariant=False, contravariant=False, infer_variance=False, default=typing.NoDefault
-----
- `overload`
- Python metaclasses, do we even care other than Protocols?
- `Final` + `final` + `override`
- Modules
- `ABC`s
- `Intersection`
- `disjoint_base`
-----
Once we have overloads, we can fill in `Tuple.__getitem__(N)` in `_update_tuple_methods`.
- Is there a useful `GetItem` - or is it a method call on "__getitem__"?
- For that matter, should `Getattr` just be a method call thing, or is it special?
--------
Move contextvars into registry?
---------
let's add `object: object | None` to `_Base`. In runtime we will reference the object it actually came from.
-----
look properly at solve.py - start with just an LLM refactor
think about conrete.py at the same time.
----------
Remove any unused code
-----




_Do this again:_

Consider `check.py` and the tests `tests/check/` - are there high level oversights/bugs? Forget missing features like function overloads etc (these are in the `README`/`future`). I'm more thinking things there the current model in `metatypes.py` breaks down (for example the current setup with typing unbound methods and such was pretty finicity, but I think usefully correct). Add anything you think of as a series of xfailing tests in `tests/check/bad_modelling/` and we'll come back to them later. Add good, but consise commentry to tests in there, don't update any other files. Pay special attention to cases where `concrete.py` isn't modelling things correctly.

It might be worth looking at https://github.com/python/typing/tree/main/conformance - at some point we're going to try port these, for now just any glaring problems (bar things we know we haven't implemented).

Having done that, including all the known things in the README (overloaded functions etc), list all the _expressions_ we can't typecheck. Keep it consise.
-------
Check once more the everything lines up wth mypy "tests". Where possible, make all the tests take the same shape as `test_basics.py`.
