"""A `m.GetAttr` is what is read from a type, which can be any type.

`get_attr` gets to the types that `concrete.concrete` has the attributes of: an alias is what it is an alias of, a
literal is its class, and a union is the union of what is read from each of it. A type var is read from its bound, or
from each of its constraints. All of them have to have the attribute, as one that is not there is `Unknown`, which is
not a subtype of anything (see `test_methods`).

`Any` has every attribute, each of which is `Any`. A `m.GetAttr` can be read from too, for `x.a.b`. A `m.Not` is only
known to be an `object`, so that is what is read from.
"""

from __future__ import annotations
import types
from typing import Any, Callable, Literal, Self

import pytest
from slypy import metatypes as m, runtime
from slypy.check import align, subtype
from slypy.check.subtype import get_attr
from slypy.typeshed import builtins, types as typeshed_types
from tests import helpers


class GetX:
    x: int

    def f(self) -> int: ...  # type: ignore[empty-body]

    def me(self) -> Self:
        return self


class GetXStr:
    x: str

    def f(self) -> str: ...  # type: ignore[empty-body]

    def me(self) -> Self:
        return self


class GetY:
    y: int


class GetNested:
    inner: GetX
    either: GetX | GetXStr


type AliasX = GetX
type AliasXOrXStr = GetX | GetXStr


# result: return a.attr
# What is read from a union is the union of what is read from each of it
def _get_attr_1(a: GetX | GetXStr) -> int | str:
    return a.x


def _get_attr_2(a: GetX | GetXStr) -> int:
    return a.x  # type: ignore[return-value]


def _get_attr_3(a: GetX | GetXStr) -> Callable[[], int | str]:
    return a.f


def _get_attr_4(a: GetX | GetXStr) -> Callable[[], int]:
    return a.f  # type: ignore[return-value]


# Which all have to have the attribute
def _get_attr_5(a: GetX | GetY) -> object:
    return a.x  # type: ignore[union-attr]


def _get_attr_6(a: GetX | None) -> object:
    return a.x  # type: ignore[union-attr]


# An alias is the type that it is an alias of
def _get_attr_7(a: AliasX) -> int:
    return a.x


def _get_attr_8(a: AliasXOrXStr) -> int | str:
    return a.x


def _get_attr_9(a: AliasXOrXStr) -> int:
    return a.x  # type: ignore[return-value]


# A literal is read from its class, and a tuple from `tuple`
def _get_attr_10(a: Literal[1]) -> Callable[[int], int]:
    return a.__add__


def _get_attr_11(a: Literal[1]) -> Callable[[str], int]:
    return a.__add__  # type: ignore[return-value]


def _get_attr_12(a: tuple[int, str]) -> Callable[[], int]:
    return a.__len__


# A type var is read from its bound
def _get_attr_13[T: GetX](a: T) -> int:
    return a.x


def _get_attr_14[T: GetX](a: T) -> str:
    return a.x  # type: ignore[return-value]


# `Any` has every attribute
def _get_attr_15(a: Any) -> object:
    return a.anything


def _get_attr_16(a: GetX | Any) -> int:
    return a.x


def _get_attr_17(a: GetX | Any) -> str:
    return a.x  # type: ignore[return-value]


# What is read can be read from
def _get_attr_18(a: GetNested) -> int:
    return a.inner.x


def _get_attr_19(a: GetNested) -> int | str:
    return a.either.x


def _get_attr_20(a: GetNested) -> int:
    return a.either.x  # type: ignore[return-value]


def _get_attr_21(a: GetNested) -> object:
    return a.inner.y  # type: ignore[attr-defined]


# The bound of a type var can be an alias, a callable or a class object
def _get_attr_22[T: AliasX](a: T) -> int:
    return a.x


def _get_attr_23[T: Callable[[int], str]](a: T) -> str:
    return a.__name__


def _get_attr_24[T: type[GetX]](a: T) -> Callable[[GetX], int]:
    return a.f


# A type var with constraints is read from each one of them
def _get_attr_25[T: (GetX, GetXStr)](a: T) -> int | str:
    return a.x


def _get_attr_26[T: (GetX, GetXStr)](a: T) -> int:
    return a.x  # type: ignore[return-value]


def _get_attr_27[T: (GetX, GetY)](a: T) -> object:
    return a.x  # type: ignore[attr-defined]


# Where `Self` is still the type var, rather than each one of them
def _get_attr_28[T: (GetX, GetXStr)](a: T) -> Callable[[], T]:
    return a.me


def _get_attr_29[T: (GetX, GetXStr)](a: T) -> Callable[[], GetX]:
    return a.me  # type: ignore[return-value]


@pytest.mark.parametrize(
    "f, attr, expected",
    [
        (_get_attr_1, "x", True),
        (_get_attr_2, "x", False),
        (_get_attr_3, "f", True),
        (_get_attr_4, "f", False),
        (_get_attr_5, "x", False),
        (_get_attr_6, "x", False),
        (_get_attr_7, "x", True),
        (_get_attr_8, "x", True),
        (_get_attr_9, "x", False),
        (_get_attr_10, "__add__", True),
        (_get_attr_11, "__add__", False),
        (_get_attr_12, "__len__", True),
        (_get_attr_13, "x", True),
        (_get_attr_14, "x", False),
        (_get_attr_15, "anything", True),
        (_get_attr_16, "x", True),
        (_get_attr_17, "x", False),
        (_get_attr_18, "inner.x", True),
        (_get_attr_19, "either.x", True),
        (_get_attr_20, "either.x", False),
        (_get_attr_21, "inner.y", False),
        (_get_attr_22, "x", True),
        (_get_attr_23, "__name__", True),
        (_get_attr_24, "f", True),
        (_get_attr_25, "x", True),
        (_get_attr_26, "x", False),
        (_get_attr_27, "x", False),
        (_get_attr_28, "me", True),
        (_get_attr_29, "me", False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_get_attr(f: types.FunctionType, attr: str, expected: bool) -> None:
    # `return a.attr` is what is read from the type of the parameter being a subtype of what is returned
    r, s = helpers.registry(
        builtins.int, builtins.str, builtins.object, builtins.NoneType, builtins.tuple, typeshed_types.FunctionType
    )
    fn = r.get(runtime.assert_name_fn(runtime.convert_and_add(r, s, f)))
    [a] = align.params_named(fn.parameters).positionals
    read = a.t
    for name in attr.split("."):
        read = m.GetAttr(read, name)
    actual = subtype.issubtype(r, read, fn.returns)
    assert (actual is None) == expected, repr(actual)


def test_get_attr() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    int_, str_, object_ = m.ClassName("builtins->int"), m.ClassName("builtins->str"), m.ClassName("builtins->object")
    x, x_str, y = (runtime.convert_and_add(r, s, t) for t in (GetX, GetXStr, GetY))
    assert get_attr(r, m.GetAttr(m.Union.make(x, x_str), "x")) == m.Union.make(int_, str_)
    assert get_attr(r, m.GetAttr(m.Union.make(x, y), "x")) == m.Unknown()
    assert get_attr(r, m.GetAttr(m.Union.make(x, m.Any()), "x")) == m.Union.make(int_, m.Any())
    # `Never` is the union of nothing
    assert get_attr(r, m.GetAttr(m.Union.make(), "x")) == m.Union.make()
    assert get_attr(r, m.GetAttr(m.Any(), "x")) == m.Any()
    assert get_attr(r, m.GetAttr(m.Unknown(), "x")) == m.Unknown()
    assert get_attr(r, m.GetAttr(m.GetAttr(runtime.convert_and_add(r, s, GetNested), "inner"), "x")) == int_
    # A callable has its `__call__`
    callable_ = runtime.convert_and_add(r, s, Callable[[int], str])
    assert get_attr(r, m.GetAttr(callable_, "__call__")) == callable_
    # All that is known of what is not something is that it is an `object`
    assert get_attr(r, m.GetAttr(m.Not(x), "x")) == m.Unknown()
    assert get_attr(r, m.GetAttr(m.Not(x), "__hash__")) == get_attr(r, m.GetAttr(object_, "__hash__"))
    with pytest.raises(NotImplementedError):
        get_attr(r, m.GetAttr(m.Intersection.make(x, y), "x"))
