"""A type arg that is left out is the default of its type var.

Python fills them in itself, but as they are: `DefaultSame[int]` is `DefaultSame[int, T]`. So `runtime` leaves them out
again, and `specialize.with_defaults` fills them in as `_issubtype` gets to them, where a default that mentions the
type vars before it is given what they are. A bare generic has all of its type args left out, the ones without a
default are `Any` (see `test_bare_generics`).

The class object of a bare generic is still generic. A type var that nothing is known of is solved as its default.
"""

from __future__ import annotations
from typing import Callable, Generic, TypeVar, cast, get_args
from slypy import metatypes as m, runtime

import pytest
from slypy.check import solve
from slypy.typeshed import builtins
from tests import helpers

TOld = TypeVar("TOld")
TOldDefault = TypeVar("TOldDefault", default=str)


class Default[T = int]:
    def __init__(self) -> None: ...

    def get(self) -> T: ...  # type: ignore[empty-body]


class DefaultPair[T, U = int]:
    def right(self) -> U: ...  # type: ignore[empty-body]


class DefaultSame[T, U = T]:
    def right(self) -> U: ...  # type: ignore[empty-body]


class DefaultNested[T, U = list[T]]: ...


class DefaultOld(Generic[TOld, TOldDefault]): ...


class DefaultChild(Default): ...


def defaults[T = int, U = list[T]]() -> tuple[T, U]: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
_default_1: Default[int] = cast(Default, None)
_default_2: Default[str] = cast(Default, None)  # type: ignore[assignment]
_default_3: Default = cast(Default[int], None)
_default_4: Default = cast(Default[str], None)  # type: ignore[assignment]
_default_5: DefaultPair[str, int] = cast(DefaultPair[str], None)
_default_6: DefaultPair[str, str] = cast(DefaultPair[str], None)  # type: ignore[assignment]
_default_7: DefaultPair[str] = cast(DefaultPair[str, int], None)
_default_8: list[Default[int]] = cast(list[Default], None)
_default_9: list[Default[str]] = cast(list[Default], None)  # type: ignore[assignment]
_default_10: DefaultOld[int, str] = cast(DefaultOld[int], None)
_default_11: DefaultOld[int, int] = cast(DefaultOld[int], None)  # type: ignore[assignment]
# As a base
_default_12: Default[int] = cast(DefaultChild, None)
_default_13: Default[str] = cast(DefaultChild, None)  # type: ignore[assignment]
# A default can mention the type vars before it
_default_14: DefaultSame[int, int] = cast(DefaultSame[int], None)
_default_15: DefaultSame[int, str] = cast(DefaultSame[int], None)  # type: ignore[assignment]
_default_16: DefaultSame[int] = cast(DefaultSame[int, int], None)
_default_17: DefaultNested[int, list[int]] = cast(DefaultNested[int], None)
_default_18: DefaultNested[int, list[str]] = cast(DefaultNested[int], None)  # type: ignore[assignment]
# A type var without a default is still `Any`, which `strict` only allows with `type-arg` ignored
_default_19: DefaultPair[str, int] = cast(DefaultPair, None)  # type: ignore[type-arg]
_default_20: DefaultPair[str, str] = cast(DefaultPair, None)  # type: ignore[type-arg, assignment]
_default_21: DefaultSame[int, str] = cast(DefaultSame, None)  # type: ignore[type-arg]
# result: b = a
# The class object of a bare generic is still generic, a type var that `b` says nothing of is solved as its default
_default_22: Callable[[], Default[int]] = Default
_default_23: Callable[[], Default[str]] = Default
_default_24: Callable[[], tuple[int, list[int]]] = defaults
_default_25: Callable[[], tuple[str, list[str]]] = defaults


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Default, Default[int], True),
        (Default, Default[str], False),
        (Default[int], Default, True),
        (Default[str], Default, False),
        (DefaultPair[str], DefaultPair[str, int], True),
        (DefaultPair[str], DefaultPair[str, str], False),
        (DefaultPair[str, int], DefaultPair[str], True),
        (list[Default], list[Default[int]], True),
        (list[Default], list[Default[str]], False),
        (DefaultOld[int], DefaultOld[int, str], True),
        (DefaultOld[int], DefaultOld[int, int], False),
        (DefaultChild, Default[int], True),
        (DefaultChild, Default[str], False),
        (DefaultSame[int], DefaultSame[int, int], True),
        (DefaultSame[int], DefaultSame[int, str], False),
        (DefaultSame[int, int], DefaultSame[int], True),
        (DefaultNested[int], DefaultNested[int, list[int]], True),
        (DefaultNested[int], DefaultNested[int, list[str]], False),
        (DefaultPair, DefaultPair[str, int], True),
        (DefaultPair, DefaultPair[str, str], False),
        (DefaultSame, DefaultSame[int, str], True),
        (type[Default], Callable[[], Default[int]], True),
        (type[Default], Callable[[], Default[str]], True),
        (defaults, Callable[[], tuple[int, list[int]]], True),
        (defaults, Callable[[], tuple[str, list[str]]], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_defaults_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def _default_method_1(a: Default) -> Callable[[], int]:
    return a.get


def _default_method_2(a: Default) -> Callable[[], str]:
    return a.get  # type: ignore[return-value]


def _default_method_3(a: DefaultPair[str]) -> Callable[[], int]:
    return a.right


def _default_method_4(a: DefaultPair[str]) -> Callable[[], str]:
    return a.right  # type: ignore[return-value]


def _default_method_5(a: DefaultSame[int]) -> Callable[[], int]:
    return a.right


def _default_method_6(a: DefaultSame[int]) -> Callable[[], str]:
    return a.right  # type: ignore[return-value]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (Default, "get", Callable[[], int], True),
        (Default, "get", Callable[[], str], False),
        (DefaultPair[str], "right", Callable[[], int], True),
        (DefaultPair[str], "right", Callable[[], str], False),
        (DefaultSame[int], "right", Callable[[], int], True),
        (DefaultSame[int], "right", Callable[[], str], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_defaults_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


def test_solve_default() -> None:
    # Nothing is known of either type var, which is only seen in what calling `defaults()` returns
    r, s = helpers.registry(builtins.int, builtins.list, builtins.object)
    fn = r.get(runtime.assert_name_fn(runtime.convert_and_add(r, s, defaults)))
    solved = solve.solve(r, fn, lambda r, unsolved: None)
    assert isinstance(solved, m.Callable)
    assert solved.returns == runtime.convert_and_add(r, s, tuple[int, list[int]])


def test_convert_default() -> None:
    r, s = helpers.registry(builtins.int, builtins.list, builtins.object)
    int_, list_ = m.ClassName("builtins->int"), m.ClassName("builtins->list")
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, DefaultNested))
    t, u = r.get(name).type_vars
    assert isinstance(t, m.TypeVar)
    assert (t.default, u.default) == (None, m.Specialized(list_, m.Tuple.make((t,))))
    # What Python fills in is that default as it is, a `list[T]` rather than a `list[int]`
    [_, filled] = get_args(DefaultNested[int])
    assert get_args(filled) == DefaultNested.__type_params__[:1]
    assert runtime.convert_and_add(r, s, DefaultNested[int]) == m.Specialized(name, m.Tuple.make((int_,)))
    assert runtime.convert_and_add(r, s, DefaultNested[int, list[int]]) == m.Specialized(
        name, m.Tuple.make((int_, m.Specialized(list_, m.Tuple.make((int_,)))))
    )
