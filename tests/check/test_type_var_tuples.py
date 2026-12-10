"""A `TypeVarTuple` is any number of types, and an unpack is what is in its place: `*Ts`, or `*tuple[int, ...]`.

Neither is a `MetaType`, as they are only valid in a few places. A `m.TypeVarTuple` is one of the `type_vars` of a
class, protocol or callable. An unpack is one of the items of a tuple, one of the args of a generic, or what `*args`
is. Each of those is a `m.Tuple`, which no unpack is left in (see `runtime.from_iterable`), as there is at most one
thing of any length in it: `tuple[int, *tuple[str, ...], bool]` has `int` as its `prefix`, `str` as its `many` and
`bool` as its `suffix`, `tuple[int, *Ts]` has `Ts` as its `many`, and `int, *tuple[str, bool]` is `int, str, bool`.

A `TypeVarTuple` is specialized as, and solved to, the `m.Tuple` of what it is (see `alignment.bind`). It is invariant.
"""

from __future__ import annotations
import dataclasses
from typing import Any, Callable, Generic, Protocol, TypeVar, TypeVarTuple, Unpack, cast

import pytest
from slypy import errors, metatypes as m, runtime
from slypy.check import align, subtype, variance
from slypy.typeshed import builtins
from tests import helpers

Ts = TypeVarTuple("Ts")
TOld = TypeVar("TOld")


def evaluate(t: object) -> object:
    """A type is a `str` where mypy cannot have it as a value: when it has a `*` in it, or mentions `Ts`."""
    return eval(t) if isinstance(t, str) else t


class Array[*Ts]:
    shape: tuple[*Ts]

    def get(self) -> tuple[*Ts]: ...  # type: ignore[empty-body]

    def set(self, *args: *Ts) -> None: ...


class Pre[T, *Ts]:
    first: T
    rest: tuple[*Ts]


class Suf[*Ts, T]:
    last: T
    rest: tuple[*Ts]


class Old(Generic[TOld, Unpack[Ts]]):
    first: TOld
    rest: tuple[Unpack[Ts]]


class Sub(Array[int, str]): ...


class SubGeneric[*Ts](Array[int, *Ts]): ...


class TupleSub[*Ts](tuple[int, *Ts]): ...


class ProtoShape[*Ts](Protocol):
    def get(self) -> tuple[*Ts]: ...


class Default[T, *Ts = *tuple[int, str]]:
    rest: tuple[*Ts]


class Init[*Ts]:
    def __init__(self, *args: *Ts) -> None: ...


def collect[*Ts](*args: *Ts) -> tuple[*Ts]: ...  # type: ignore[empty-body]


def head[T, *Ts](x: T, *args: *Ts) -> tuple[*Ts, T]: ...  # type: ignore[empty-body]


def pair[*Ts](a: tuple[*Ts], b: tuple[*Ts]) -> tuple[*Ts]: ...  # type: ignore[empty-body]


def call[*Ts, R](f: Callable[[*Ts], R], *args: *Ts) -> R: ...  # type: ignore[empty-body]


def swap[T, *Ts](t: tuple[T, *Ts]) -> tuple[*Ts, T]: ...  # type: ignore[empty-body]


def opt[*Ts](x: int = 0, *args: *Ts) -> tuple[*Ts]: ...  # type: ignore[empty-body]


def first[T, *Ts](t: tuple[T, *Ts]) -> T: ...  # type: ignore[empty-body]


def wrap[*Ts](*args: *Ts) -> Array[*Ts]: ...  # type: ignore[empty-body]


def unwrap[*Ts](a: Array[*Ts]) -> tuple[*Ts]: ...  # type: ignore[empty-body]


def after_int[*Ts](f: Callable[[int, *Ts], None]) -> tuple[*Ts]: ...  # type: ignore[empty-body]


def fixed(*args: *tuple[int, str]) -> None: ...


def fixed_many(*args: *tuple[int, *tuple[str, ...]]) -> None: ...


def fixed_suffix(*args: *tuple[*tuple[str, ...], int]) -> None: ...


def many(*args: int) -> None: ...


def named(x: int, *args: *tuple[str, bool]) -> None: ...


# result: b = cast(a, None)
# An unpack of a tuple of any length is any number of items, with those before and after it as they are
_unpack_1: tuple[int, *tuple[str, ...]] = cast(tuple[int], None)
_unpack_2: tuple[int, *tuple[str, ...]] = cast(tuple[int, str], None)
_unpack_3: tuple[int, *tuple[str, ...]] = cast(tuple[int, str, str], None)
_unpack_4: tuple[int, *tuple[str, ...]] = cast(tuple[int, int], None)  # type: ignore[assignment]
_unpack_5: tuple[int, *tuple[str, ...]] = cast(tuple[()], None)  # type: ignore[assignment]
_unpack_6: tuple[int, *tuple[str, ...], bool] = cast(tuple[int, bool], None)
_unpack_7: tuple[int, *tuple[str, ...], bool] = cast(tuple[int, str, str, bool], None)
_unpack_8: tuple[int, *tuple[str, ...], bool] = cast(tuple[int], None)  # type: ignore[assignment]
_unpack_9: tuple[int, *tuple[str, ...], bool] = cast(tuple[int, str], None)  # type: ignore[assignment]
# It is not of a known length
_unpack_10: tuple[int, str] = cast(tuple[int, *tuple[str, ...]], None)  # type: ignore[assignment]
_unpack_11: tuple[int | str, ...] = cast(tuple[int, *tuple[str, ...]], None)
_unpack_12: tuple[int, ...] = cast(tuple[int, *tuple[str, ...]], None)  # type: ignore[assignment]
_unpack_13: tuple[object, ...] = cast(tuple[int, *tuple[str, ...], bool], None)
_unpack_14: tuple[int, *tuple[str, ...]] = cast(tuple[int, ...], None)  # type: ignore[assignment]
_unpack_15: tuple[int, *tuple[int, ...]] = cast(tuple[int, ...], None)  # type: ignore[assignment]
# Both of them can have one
_unpack_16: tuple[int, *tuple[str, ...], bool] = cast(tuple[int, *tuple[str, ...], bool], None)
_unpack_17: tuple[int, *tuple[int, ...]] = cast(tuple[int, *tuple[bool, ...]], None)
_unpack_18: tuple[int, *tuple[bool, ...]] = cast(tuple[int, *tuple[int, ...]], None)  # type: ignore[assignment]
_unpack_19: tuple[int, *tuple[str, ...]] = cast(tuple[int, str, *tuple[str, ...]], None)
_unpack_20: tuple[int, str, *tuple[str, ...]] = cast(tuple[int, *tuple[str, ...]], None)  # type: ignore[assignment]
_unpack_21: tuple[int, *tuple[str, ...], bool] = cast(tuple[int, *tuple[str, ...]], None)  # type: ignore[assignment]
_unpack_22: tuple[*tuple[int, ...], str] = cast(tuple[int, str], None)
_unpack_23: tuple[*tuple[int, ...], str] = cast(tuple[str], None)
_unpack_24: tuple[*tuple[int, ...], str] = cast(tuple[int], None)  # type: ignore[assignment]
_unpack_25: tuple[int, ...] = cast(tuple[*tuple[int, ...], int], None)
_unpack_26: tuple[str, *tuple[int, ...], str] = cast(tuple[str, *tuple[bool, ...], str], None)
_unpack_27: tuple[str, *tuple[int, ...], str] = cast(tuple[str, str, *tuple[int, ...], str], None)  # type: ignore[assignment]
_unpack_28: tuple[str, *tuple[int | str, ...], str] = cast(tuple[str, str, *tuple[int, ...], str], None)
# Which do not have to be in the same place, as it is every length that has to be a subtype
_unpack_29: tuple[int, *tuple[int, ...]] = cast(tuple[*tuple[int, ...], int], None)
_unpack_30: tuple[*tuple[int, ...], int] = cast(tuple[int, *tuple[int, ...]], None)
_unpack_31: tuple[int, int, *tuple[Any, ...]] = cast(tuple[int, *tuple[str, ...], int], None)  # type: ignore[assignment]
_unpack_32: tuple[int, *tuple[str, ...], int] = cast(tuple[int, int, *tuple[Any, ...]], None)  # type: ignore[assignment]
# Only `tuple[Any, ...]` is compatible with every tuple, not an unpack of it
_unpack_33: tuple[int, *tuple[int, ...]] = cast(tuple[Any, ...], None)
_unpack_34: tuple[int, str] = cast(tuple[int, *tuple[Any, ...]], None)  # type: ignore[assignment]
_unpack_35: tuple[str, str] = cast(tuple[int, *tuple[Any, ...]], None)  # type: ignore[assignment]
_unpack_36: tuple[int] = cast(tuple[int, str, *tuple[Any, ...]], None)  # type: ignore[assignment]
_unpack_37: tuple[int, str] = cast(tuple[*tuple[Any, ...], str], None)  # type: ignore[assignment]
_unpack_38: tuple[int, *tuple[Any, ...]] = cast(tuple[int, str], None)
_unpack_39: tuple[int, *tuple[Any, ...]] = cast(tuple[str, str], None)  # type: ignore[assignment]
# An unpack of a tuple of known length is its items, and `Unpack` is the same as `*`
_unpack_40: tuple[int, str, bool] = cast(tuple[int, *tuple[str, bool]], None)
_unpack_41: tuple[int, *tuple[str, ...]] = cast(tuple[int, Unpack[tuple[str, ...]]], None)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (tuple[int], "tuple[int, *tuple[str, ...]]", True),
        (tuple[int, str], "tuple[int, *tuple[str, ...]]", True),
        (tuple[int, str, str], "tuple[int, *tuple[str, ...]]", True),
        (tuple[int, int], "tuple[int, *tuple[str, ...]]", False),
        (tuple[()], "tuple[int, *tuple[str, ...]]", False),
        (tuple[int, bool], "tuple[int, *tuple[str, ...], bool]", True),
        (tuple[int, str, str, bool], "tuple[int, *tuple[str, ...], bool]", True),
        (tuple[int], "tuple[int, *tuple[str, ...], bool]", False),
        (tuple[int, str], "tuple[int, *tuple[str, ...], bool]", False),
        ("tuple[int, *tuple[str, ...]]", tuple[int, str], False),
        ("tuple[int, *tuple[str, ...]]", tuple[int | str, ...], True),
        ("tuple[int, *tuple[str, ...]]", tuple[int, ...], False),
        ("tuple[int, *tuple[str, ...], bool]", tuple[object, ...], True),
        (tuple[int, ...], "tuple[int, *tuple[str, ...]]", False),
        (tuple[int, ...], "tuple[int, *tuple[int, ...]]", False),
        ("tuple[int, *tuple[str, ...], bool]", "tuple[int, *tuple[str, ...], bool]", True),
        ("tuple[int, *tuple[bool, ...]]", "tuple[int, *tuple[int, ...]]", True),
        ("tuple[int, *tuple[int, ...]]", "tuple[int, *tuple[bool, ...]]", False),
        ("tuple[int, str, *tuple[str, ...]]", "tuple[int, *tuple[str, ...]]", True),
        ("tuple[int, *tuple[str, ...]]", "tuple[int, str, *tuple[str, ...]]", False),
        ("tuple[int, *tuple[str, ...]]", "tuple[int, *tuple[str, ...], bool]", False),
        (tuple[int, str], "tuple[*tuple[int, ...], str]", True),
        (tuple[str], "tuple[*tuple[int, ...], str]", True),
        (tuple[int], "tuple[*tuple[int, ...], str]", False),
        ("tuple[*tuple[int, ...], int]", tuple[int, ...], True),
        ("tuple[str, *tuple[bool, ...], str]", "tuple[str, *tuple[int, ...], str]", True),
        ("tuple[str, str, *tuple[int, ...], str]", "tuple[str, *tuple[int, ...], str]", False),
        ("tuple[str, str, *tuple[int, ...], str]", "tuple[str, *tuple[int | str, ...], str]", True),
        ("tuple[*tuple[int, ...], int]", "tuple[int, *tuple[int, ...]]", True),
        ("tuple[int, *tuple[int, ...]]", "tuple[*tuple[int, ...], int]", True),
        ("tuple[int, *tuple[str, ...], int]", "tuple[int, int, *tuple[Any, ...]]", False),
        ("tuple[int, int, *tuple[Any, ...]]", "tuple[int, *tuple[str, ...], int]", False),
        (tuple[Any, ...], "tuple[int, *tuple[int, ...]]", True),
        ("tuple[int, *tuple[Any, ...]]", tuple[int, str], False),
        ("tuple[int, *tuple[Any, ...]]", tuple[str, str], False),
        ("tuple[int, str, *tuple[Any, ...]]", tuple[int], False),
        ("tuple[*tuple[Any, ...], str]", tuple[int, str], False),
        (tuple[int, str], "tuple[int, *tuple[Any, ...]]", True),
        (tuple[str, str], "tuple[int, *tuple[Any, ...]]", False),
        ("tuple[int, *tuple[str, bool]]", tuple[int, str, bool], True),
        (tuple[int, Unpack[tuple[str, ...]]], "tuple[int, *tuple[str, ...]]", True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_unpack_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object)
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


class _Same[*Ts]:
    def same(self) -> None:
        # result: b = cast(a, None)
        # Where it is not solved, a `TypeVarTuple` is only itself: it could be of any length, of any types
        _same_1: tuple[*Ts] = cast(tuple[*Ts], None)
        _same_2: tuple[int, *Ts] = cast(tuple[int, *Ts], None)
        _same_3: tuple[object, *Ts] = cast(tuple[int, *Ts], None)
        _same_4: tuple[int, *Ts] = cast(tuple[*Ts], None)  # type: ignore[assignment]
        _same_5: tuple[*Ts] = cast(tuple[int, *Ts], None)  # type: ignore[assignment]
        _same_6: tuple[*Ts, int] = cast(tuple[int, *Ts], None)  # type: ignore[assignment]
        _same_7: tuple[*Ts] = cast(tuple[int, str], None)  # type: ignore[assignment]
        _same_8: tuple[*Ts] = cast(tuple[()], None)  # type: ignore[assignment]
        _same_9: tuple[*Ts] = cast(tuple[object, ...], None)  # type: ignore[assignment]
        _same_10: tuple[int, str] = cast(tuple[*Ts], None)  # type: ignore[assignment]
        _same_11: tuple[()] = cast(tuple[*Ts], None)  # type: ignore[assignment]
        # Each of whatever it is, is an `object`
        _same_12: tuple[object, ...] = cast(tuple[*Ts], None)
        _same_13: tuple[int, ...] = cast(tuple[*Ts], None)  # type: ignore[assignment]
        _same_14: tuple[int, *tuple[object, ...]] = cast(tuple[int, *Ts], None)
        _same_15: tuple[int, *tuple[object, ...]] = cast(tuple[*Ts], None)  # type: ignore[assignment]
        _same_16: tuple[Any, ...] = cast(tuple[*Ts], None)
        _same_17: tuple[*Ts] = cast(tuple[Any, ...], None)
        # As `*args`, and as an arg of a generic
        _same_18: Callable[[*Ts], None] = cast(Callable[[*Ts], None], None)
        _same_19: Callable[[*Ts], None] = cast(Callable[[*tuple[object, ...]], None], None)
        _same_20: Callable[[*Ts], None] = cast(Callable[[*tuple[int, ...]], None], None)  # type: ignore[assignment]
        _same_21: Callable[[*Ts], None] = cast(Callable[[int, str], None], None)  # type: ignore[assignment]
        _same_22: Callable[[int, *Ts], None] = cast(Callable[[*Ts], None], None)  # type: ignore[assignment]
        _same_23: Callable[[int, str], None] = cast(Callable[[*Ts], None], None)  # type: ignore[assignment]
        _same_24: Array[*Ts] = cast(Array[*Ts], None)
        _same_25: Array[int, *Ts] = cast(Array[*Ts], None)  # type: ignore[assignment]
        _same_26: Array[*Ts] = cast(Array[*tuple[Any, ...]], None)
        _same_27: Array[*Ts] = cast(Array[*tuple[object, ...]], None)  # type: ignore[assignment]
        # See DISAGREE_VARIANCE below
        _same_28: Array[*tuple[object, ...]] = cast(Array[*Ts], None)


DISAGREE_VARIANCE = pytest.mark.xfail(
    reason="DISAGREE: mypy has a `TypeVarTuple` as covariant. We have it as invariant, as the typing spec does (and as "
    "`Array.set` takes it), so these are `False`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        ("tuple[*Ts]", "tuple[*Ts]", True),
        ("tuple[int, *Ts]", "tuple[int, *Ts]", True),
        ("tuple[int, *Ts]", "tuple[object, *Ts]", True),
        ("tuple[*Ts]", "tuple[int, *Ts]", False),
        ("tuple[int, *Ts]", "tuple[*Ts]", False),
        ("tuple[int, *Ts]", "tuple[*Ts, int]", False),
        (tuple[int, str], "tuple[*Ts]", False),
        (tuple[()], "tuple[*Ts]", False),
        (tuple[object, ...], "tuple[*Ts]", False),
        ("tuple[*Ts]", tuple[int, str], False),
        ("tuple[*Ts]", tuple[()], False),
        ("tuple[*Ts]", tuple[object, ...], True),
        ("tuple[*Ts]", tuple[int, ...], False),
        ("tuple[int, *Ts]", "tuple[int, *tuple[object, ...]]", True),
        ("tuple[*Ts]", "tuple[int, *tuple[object, ...]]", False),
        ("tuple[*Ts]", tuple[Any, ...], True),
        (tuple[Any, ...], "tuple[*Ts]", True),
        ("Callable[[*Ts], None]", "Callable[[*Ts], None]", True),
        ("Callable[[*tuple[object, ...]], None]", "Callable[[*Ts], None]", True),
        ("Callable[[*tuple[int, ...]], None]", "Callable[[*Ts], None]", False),
        (Callable[[int, str], None], "Callable[[*Ts], None]", False),
        ("Callable[[*Ts], None]", "Callable[[int, *Ts], None]", False),
        ("Callable[[*Ts], None]", Callable[[int, str], None], False),
        ("Array[*Ts]", "Array[*Ts]", True),
        ("Array[*Ts]", "Array[int, *Ts]", False),
        ("Array[*tuple[Any, ...]]", "Array[*Ts]", True),
        ("Array[*tuple[object, ...]]", "Array[*Ts]", False),
        pytest.param("Array[*Ts]", "Array[*tuple[object, ...]]", True, marks=DISAGREE_VARIANCE),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_same_e2e(a: object, b: object, expected: bool) -> None:
    r, _ = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    s = runtime.Scope(at=m.ClassName("Same"))  # as if inside of `class Same[*Ts]`
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


# result: b = cast(a, None)
# A `TypeVarTuple` is whichever args are left over, which could be none of them
_class_1: Array[int, str] = cast(Array[int, str], None)
_class_2: Array[int] = cast(Array[int, str], None)  # type: ignore[assignment]
_class_3: Array[int, str] = cast(Array[int], None)  # type: ignore[assignment]
_class_4: Array[bool] = cast(Array[int], None)  # type: ignore[assignment]
_class_5: Array[()] = cast(Array[()], None)
_class_6: Array[()] = cast(Array[int], None)  # type: ignore[assignment]
_class_7: Array[int] = cast(Array[()], None)  # type: ignore[assignment]
_class_8: Pre[int, str, bool] = cast(Pre[int, str, bool], None)
_class_9: Pre[int, str] = cast(Pre[int, str, bool], None)  # type: ignore[assignment]
_class_10: Pre[int] = cast(Pre[int], None)
_class_11: Pre[object, str] = cast(Pre[int, str], None)  # type: ignore[assignment]
_class_12: Suf[int, str, bool] = cast(Suf[int, str, bool], None)
_class_13: Suf[int, str, object] = cast(Suf[int, str, bool], None)  # type: ignore[assignment]
_class_14: Old[int, str, bool] = cast(Old[int, str, bool], None)
_class_15: Old[int, str] = cast(Old[int, str, bool], None)  # type: ignore[assignment]
# An arg can be an unpack
_class_16: Array[int, *tuple[str, ...]] = cast(Array[int, *tuple[str, ...]], None)
_class_17: Array[int, str] = cast(Array[int, *tuple[str, ...]], None)  # type: ignore[assignment]
_class_18: Array[int, int] = cast(Array[*tuple[int, ...]], None)  # type: ignore[assignment]
# `Any` is compatible with whatever it is
_class_19: Array[Any] = cast(Array[int], None)
_class_20: Array[int] = cast(Array[Any], None)
_class_21: Array[int, str] = cast(Array[*tuple[Any, ...]], None)
_class_22: Array[*tuple[Any, ...]] = cast(Array[int, str], None)
_class_23: Array[int, str] = cast(Array, None)  # type: ignore[type-arg]
_class_24: Array = cast(Array[int, str], None)  # type: ignore[type-arg]
# Bases
_class_25: Array[int, str] = cast(Sub, None)
_class_26: Array[int] = cast(Sub, None)  # type: ignore[assignment]
_class_27: Array[int, str, bool] = cast(SubGeneric[str, bool], None)
_class_28: Array[str, bool] = cast(SubGeneric[str, bool], None)  # type: ignore[assignment]
_class_29: tuple[int, str] = cast(TupleSub[str], None)
_class_30: tuple[int | str, ...] = cast(TupleSub[str], None)
_class_31: tuple[int, ...] = cast(TupleSub[str], None)  # type: ignore[assignment]
_class_32: ProtoShape[int, str] = cast(Array[int, str], None)
_class_33: ProtoShape[int] = cast(Array[int, str], None)  # type: ignore[assignment]
# See DISAGREE_VARIANCE above
_class_34: Array[int] = cast(Array[bool], None)
_class_35: Array[object] = cast(Array[int], None)
_class_36: Array[*tuple[object, ...]] = cast(Array[int], None)
_class_37: Array[*tuple[int, ...]] = cast(Array[int, int], None)
_class_38: Array[int, *tuple[str, ...]] = cast(Array[int, str], None)
_class_39: Array[*tuple[int, ...]] = cast(Array[*tuple[bool, ...]], None)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Array[int, str], Array[int, str], True),
        (Array[int, str], Array[int], False),
        (Array[int], Array[int, str], False),
        (Array[int], Array[bool], False),
        (Array[()], Array[()], True),
        (Array[int], Array[()], False),
        (Array[()], Array[int], False),
        (Pre[int, str, bool], Pre[int, str, bool], True),
        (Pre[int, str, bool], Pre[int, str], False),
        (Pre[int], Pre[int], True),
        (Pre[int, str], Pre[object, str], False),
        (Suf[int, str, bool], Suf[int, str, bool], True),
        (Suf[int, str, bool], Suf[int, str, object], False),
        (Old[int, str, bool], Old[int, str, bool], True),
        (Old[int, str, bool], Old[int, str], False),
        ("Array[int, *tuple[str, ...]]", "Array[int, *tuple[str, ...]]", True),
        ("Array[int, *tuple[str, ...]]", Array[int, str], False),
        ("Array[*tuple[int, ...]]", Array[int, int], False),
        (Array[int], Array[Any], True),
        (Array[Any], Array[int], True),
        ("Array[*tuple[Any, ...]]", Array[int, str], True),
        (Array[int, str], "Array[*tuple[Any, ...]]", True),
        (Array, Array[int, str], True),
        (Array[int, str], Array, True),
        (Sub, Array[int, str], True),
        (Sub, Array[int], False),
        (SubGeneric[str, bool], Array[int, str, bool], True),
        (SubGeneric[str, bool], Array[str, bool], False),
        (TupleSub[str], tuple[int, str], True),
        (TupleSub[str], tuple[int | str, ...], True),
        (TupleSub[str], tuple[int, ...], False),
        (Array[int, str], ProtoShape[int, str], True),
        (Array[int, str], ProtoShape[int], False),
        pytest.param(Array[bool], Array[int], True, marks=DISAGREE_VARIANCE),
        pytest.param(Array[int], Array[object], True, marks=DISAGREE_VARIANCE),
        pytest.param(Array[int], "Array[*tuple[object, ...]]", True, marks=DISAGREE_VARIANCE),
        pytest.param(Array[int, int], "Array[*tuple[int, ...]]", True, marks=DISAGREE_VARIANCE),
        pytest.param(Array[int, str], "Array[int, *tuple[str, ...]]", True, marks=DISAGREE_VARIANCE),
        pytest.param("Array[*tuple[bool, ...]]", "Array[*tuple[int, ...]]", True, marks=DISAGREE_VARIANCE),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_class_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.tuple)
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


def _attr() -> None:
    # result: b = cast(a, None).attr
    _attr_1: tuple[int, str] = cast(Array[int, str], None).shape
    _attr_2: tuple[int] = cast(Array[int, str], None).shape  # type: ignore[assignment]
    _attr_3: tuple[()] = cast(Array[()], None).shape
    _attr_4: tuple[int, ...] = cast(Array[*tuple[int, ...]], None).shape
    _attr_5: Callable[[], tuple[int, str]] = cast(Array[int, str], None).get
    # As `*args`, it is what each of the args is
    _attr_6: Callable[[int, str], None] = cast(Array[int, str], None).set
    _attr_7: Callable[[int], None] = cast(Array[int, str], None).set  # type: ignore[assignment]
    _attr_8: Callable[[], None] = cast(Array[()], None).set
    _attr_9: Callable[[int], None] = cast(Array[*tuple[int, ...]], None).set
    _attr_10: Callable[[int, int, int], None] = cast(Array[*tuple[int, ...]], None).set
    _attr_11: Callable[[str], None] = cast(Array[*tuple[int, ...]], None).set  # type: ignore[assignment]
    # The other type vars are the args before and after it
    _attr_12: int = cast(Pre[int, str, bool], None).first
    _attr_13: tuple[str, bool] = cast(Pre[int, str, bool], None).rest
    _attr_14: tuple[()] = cast(Pre[int], None).rest
    _attr_15: bool = cast(Suf[int, str, bool], None).last
    _attr_16: tuple[int, str] = cast(Suf[int, str, bool], None).rest
    _attr_17: int = cast(Old[int, str, bool], None).first
    _attr_18: tuple[str, bool] = cast(Old[int, str, bool], None).rest
    # Which an unpack of a tuple of any length is as many of as are needed
    _attr_19: tuple[str, ...] = cast(Pre[int, *tuple[str, ...]], None).rest
    _attr_20: int = cast(Pre[*tuple[int, ...]], None).first
    _attr_21: tuple[int, ...] = cast(Pre[*tuple[int, ...]], None).rest
    # A tuple with an unpack of any length has the methods of a tuple of any length
    _attr_22: Callable[[], int] = cast(TupleSub[str], None).__len__
    _attr_23: Callable[[int], int | str] = cast(TupleSub[str], None).__getitem__
    _attr_24: Callable[[int], int] = cast(TupleSub[str], None).__getitem__  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, attr, b, expected",
    [
        (Array[int, str], "shape", tuple[int, str], True),
        (Array[int, str], "shape", tuple[int], False),
        (Array[()], "shape", tuple[()], True),
        ("Array[*tuple[int, ...]]", "shape", tuple[int, ...], True),
        (Array[int, str], "get", Callable[[], tuple[int, str]], True),
        (Array[int, str], "set", Callable[[int, str], None], True),
        (Array[int, str], "set", Callable[[int], None], False),
        (Array[()], "set", Callable[[], None], True),
        ("Array[*tuple[int, ...]]", "set", Callable[[int], None], True),
        ("Array[*tuple[int, ...]]", "set", Callable[[int, int, int], None], True),
        ("Array[*tuple[int, ...]]", "set", Callable[[str], None], False),
        (Pre[int, str, bool], "first", int, True),
        (Pre[int, str, bool], "rest", tuple[str, bool], True),
        (Pre[int], "rest", tuple[()], True),
        (Suf[int, str, bool], "last", bool, True),
        (Suf[int, str, bool], "rest", tuple[int, str], True),
        (Old[int, str, bool], "first", int, True),
        (Old[int, str, bool], "rest", tuple[str, bool], True),
        ("Pre[int, *tuple[str, ...]]", "rest", tuple[str, ...], True),
        ("Pre[*tuple[int, ...]]", "first", int, True),
        ("Pre[*tuple[int, ...]]", "rest", tuple[int, ...], True),
        (TupleSub[str], "__len__", Callable[[], int], True),
        (TupleSub[str], "__getitem__", Callable[[int], int | str], True),
        (TupleSub[str], "__getitem__", Callable[[int], int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_attr_e2e(a: object, attr: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(
        builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType, builtins.tuple
    )
    actual = helpers.issubtype_attr(r, s, evaluate(a), attr, evaluate(b))
    assert (actual is None) == expected, repr(actual)


# result: b = a
# A `TypeVarTuple` is solved as the tuple of whatever is in its place
_solve_1: Callable[[int, str], tuple[int, str]] = collect
_solve_2: Callable[[], tuple[()]] = collect
_solve_3: Callable[[int, str], tuple[object, ...]] = collect
_solve_4: Callable[[int, str], tuple[int]] = collect  # type: ignore[assignment]
_solve_5: Callable[[int, str, bool], tuple[str, bool, int]] = head
_solve_6: Callable[[int], tuple[int]] = head
_solve_7: Callable[[], tuple[()]] = head  # type: ignore[assignment]
_solve_8: Callable[[int, str, bool], tuple[int, str, bool]] = head  # type: ignore[assignment]
_solve_9: Callable[[tuple[int, str, bool]], tuple[str, bool, int]] = swap
_solve_10: Callable[[tuple[int, str, bool]], tuple[int, str, bool]] = swap  # type: ignore[assignment]
_solve_11: Callable[[], tuple[()]] = opt
_solve_12: Callable[[int, str], tuple[str]] = opt
_solve_13: Callable[[tuple[int, str]], int] = first
_solve_14: Callable[[tuple[int, str]], str] = first  # type: ignore[assignment]
_solve_15: Callable[[tuple[()]], int] = first  # type: ignore[assignment]
_solve_16: Callable[[tuple[int, ...]], int] = first  # type: ignore[assignment]
# It is one tuple, which all of its bounds have to be: not the tuple of the union of each of their items
_solve_17: Callable[[tuple[int, str], tuple[int, str]], tuple[int, str]] = pair
_solve_18: Callable[[tuple[int], tuple[bool]], tuple[int]] = pair
_solve_19: Callable[[tuple[int], tuple[int, str]], tuple[int]] = pair  # type: ignore[assignment]
_solve_20: Callable[[tuple[int], tuple[str]], tuple[int | str]] = pair  # type: ignore[assignment]
# From the parameters of a callable, and from the args of a generic
_solve_21: Callable[[Callable[[int, str], bool], int, str], bool] = call
_solve_22: Callable[[Callable[[int, str], bool], int], bool] = call  # type: ignore[assignment]
_solve_23: Callable[[Callable[[int, str, bool], None]], tuple[str, bool]] = after_int
_solve_24: Callable[[Callable[[int], None]], tuple[()]] = after_int
_solve_25: Callable[[Callable[[str], None]], tuple[()]] = after_int  # type: ignore[assignment]
_solve_26: Callable[[Callable[[], None]], tuple[()]] = after_int  # type: ignore[assignment]
_solve_27: Callable[[int, str], Array[int, str]] = wrap
_solve_28: Callable[[int, str], Array[str, int]] = wrap  # type: ignore[assignment]
_solve_29: Callable[[Array[int, str]], tuple[int, str]] = unwrap
_solve_30: Callable[[Array[int, str]], tuple[int]] = unwrap  # type: ignore[assignment]
_solve_31: Callable[[Array[*tuple[int, ...]]], tuple[int, ...]] = unwrap
# As is the class of a generic, by what it is constructed from
_solve_32: Callable[[int, str], Init[int, str]] = Init
_solve_33: Callable[[], Init[()]] = Init
_solve_34: Callable[[int, str], Init[int]] = Init  # type: ignore[assignment]
_solve_35: Callable[[int, str], Init[int, str]] = Init[int, str]
_solve_36: Callable[[int], Init[int, str]] = Init[int, str]  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (collect, Callable[[int, str], tuple[int, str]], True),
        (collect, Callable[[], tuple[()]], True),
        (collect, Callable[[int, str], tuple[object, ...]], True),
        (collect, Callable[[int, str], tuple[int]], False),
        (head, Callable[[int, str, bool], tuple[str, bool, int]], True),
        (head, Callable[[int], tuple[int]], True),
        (head, Callable[[], tuple[()]], False),
        (head, Callable[[int, str, bool], tuple[int, str, bool]], False),
        (swap, Callable[[tuple[int, str, bool]], tuple[str, bool, int]], True),
        (swap, Callable[[tuple[int, str, bool]], tuple[int, str, bool]], False),
        (opt, Callable[[], tuple[()]], True),
        (opt, Callable[[int, str], tuple[str]], True),
        (first, Callable[[tuple[int, str]], int], True),
        (first, Callable[[tuple[int, str]], str], False),
        (first, Callable[[tuple[()]], int], False),
        (first, Callable[[tuple[int, ...]], int], False),
        (pair, Callable[[tuple[int, str], tuple[int, str]], tuple[int, str]], True),
        (pair, Callable[[tuple[int], tuple[bool]], tuple[int]], True),
        (pair, Callable[[tuple[int], tuple[int, str]], tuple[int]], False),
        (pair, Callable[[tuple[int], tuple[str]], tuple[int | str]], False),
        (call, Callable[[Callable[[int, str], bool], int, str], bool], True),
        (call, Callable[[Callable[[int, str], bool], int], bool], False),
        (after_int, Callable[[Callable[[int, str, bool], None]], tuple[str, bool]], True),
        (after_int, Callable[[Callable[[int], None]], tuple[()]], True),
        (after_int, Callable[[Callable[[str], None]], tuple[()]], False),
        (after_int, Callable[[Callable[[], None]], tuple[()]], False),
        (wrap, Callable[[int, str], Array[int, str]], True),
        (wrap, Callable[[int, str], Array[str, int]], False),
        (unwrap, Callable[[Array[int, str]], tuple[int, str]], True),
        (unwrap, Callable[[Array[int, str]], tuple[int]], False),
        (unwrap, "Callable[[Array[*tuple[int, ...]]], tuple[int, ...]]", True),
        (type[Init], Callable[[int, str], Init[int, str]], True),
        (type[Init], Callable[[], Init[()]], True),
        (type[Init], Callable[[int, str], Init[int]], False),
        (type[Init[int, str]], Callable[[int, str], Init[int, str]], True),
        (type[Init[int, str]], Callable[[int], Init[int, str]], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_solve_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


# result: b = a
# `*args` that is an unpack of a tuple takes its items, each in its own place
_args_1: Callable[[int, str], None] = fixed
_args_2: Callable[[*tuple[int, str]], None] = fixed
_args_3: Callable[[int], None] = fixed  # type: ignore[assignment]
_args_4: Callable[[int, str, bool], None] = fixed  # type: ignore[assignment]
_args_5: Callable[[str, int], None] = fixed  # type: ignore[assignment]
_args_6: Callable[[int, str, bool], None] = named
_args_7: Callable[[int, str], None] = named  # type: ignore[assignment]
_args_8: Callable[[int], None] = fixed_many
_args_9: Callable[[int, str, str], None] = fixed_many
_args_10: Callable[[int, *tuple[str, ...]], None] = fixed_many
_args_11: Callable[[*tuple[int, *tuple[str, ...]]], None] = fixed_many
_args_12: Callable[[], None] = fixed_many  # type: ignore[assignment]
_args_13: Callable[[int, int], None] = fixed_many  # type: ignore[assignment]
_args_14: Callable[[*tuple[int, ...]], None] = fixed_many  # type: ignore[assignment]
_args_15: Callable[[*tuple[str, ...], int], None] = fixed_suffix
_args_16: Callable[[str], None] = fixed_suffix  # type: ignore[assignment]
# One of any length is the same as `*args` that is not an unpack
_args_17: Callable[[*tuple[int, ...]], None] = many
_args_18: Callable[[int, *tuple[int, ...]], None] = many
_args_19: Callable[[int, int], None] = many
_args_20: Callable[[int, str], None] = cast(Callable[[int, *tuple[str, ...]], None], None)
_args_21: Callable[[int, *tuple[str, ...]], None] = cast(Callable[[int, str], None], None)  # type: ignore[assignment]
_args_22: Callable[[*tuple[str, ...], int], None] = cast(Callable[[*tuple[str, ...]], None], None)  # type: ignore[assignment]
# See DISAGREE_ARGS_SUFFIX below
_args_23: Callable[[int], None] = fixed_suffix  # type: ignore[assignment]
_args_24: Callable[[str, str, int], None] = fixed_suffix  # type: ignore[assignment]
_args_25: Callable[[str, int], None] = cast(Callable[[*tuple[str, ...], int], None], None)  # type: ignore[assignment]
_args_26: Callable[[*tuple[str, ...], int], None] = cast(Callable[[*tuple[str | int, ...]], None], None)  # type: ignore[assignment]

DISAGREE_ARGS_SUFFIX = pytest.mark.xfail(
    reason="DISAGREE: mypy does not match the items after an unpack of any length in `*args` with positional "
    "parameters. We compare all that `*args` takes as a tuple, so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (fixed, Callable[[int, str], None], True),
        (fixed, "Callable[[*tuple[int, str]], None]", True),
        (fixed, Callable[[int], None], False),
        (fixed, Callable[[int, str, bool], None], False),
        (fixed, Callable[[str, int], None], False),
        (named, Callable[[int, str, bool], None], True),
        (named, Callable[[int, str], None], False),
        (fixed_many, Callable[[int], None], True),
        (fixed_many, Callable[[int, str, str], None], True),
        (fixed_many, "Callable[[int, *tuple[str, ...]], None]", True),
        (fixed_many, "Callable[[*tuple[int, *tuple[str, ...]]], None]", True),
        (fixed_many, Callable[[], None], False),
        (fixed_many, Callable[[int, int], None], False),
        (fixed_many, "Callable[[*tuple[int, ...]], None]", False),
        (fixed_suffix, "Callable[[*tuple[str, ...], int], None]", True),
        (fixed_suffix, Callable[[str], None], False),
        (many, "Callable[[*tuple[int, ...]], None]", True),
        (many, "Callable[[int, *tuple[int, ...]], None]", True),
        (many, Callable[[int, int], None], True),
        ("Callable[[int, *tuple[str, ...]], None]", Callable[[int, str], None], True),
        (Callable[[int, str], None], "Callable[[int, *tuple[str, ...]], None]", False),
        ("Callable[[*tuple[str, ...]], None]", "Callable[[*tuple[str, ...], int], None]", False),
        pytest.param(fixed_suffix, Callable[[int], None], False, marks=DISAGREE_ARGS_SUFFIX),
        pytest.param(fixed_suffix, Callable[[str, str, int], None], False, marks=DISAGREE_ARGS_SUFFIX),
        pytest.param(
            "Callable[[*tuple[str, ...], int], None]", Callable[[str, int], None], False, marks=DISAGREE_ARGS_SUFFIX
        ),
        pytest.param(
            "Callable[[*tuple[str | int, ...]], None]",
            "Callable[[*tuple[str, ...], int], None]",
            False,
            marks=DISAGREE_ARGS_SUFFIX,
        ),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_args_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


Int = m.ClassName("builtins->int")
Str = m.ClassName("builtins->str")
Bool = m.ClassName("builtins->bool")
T = m.TypeVar(name="T", index=0, at=m.ClassName("A"), bound=m.Intersection.make(), variance=m.Variance.INVARIANT)
U = m.TypeVar(name="U", index=0, at=m.ClassName("A"), bound=m.Intersection.make(), variance=m.Variance.INVARIANT)
Vs = m.TypeVarTuple(name="Vs", index=0, at=m.ClassName("A"))
Ws = m.TypeVarTuple(name="Ws", index=0, at=m.FnName("f"))
VsDefault = m.TypeVarTuple(name="Vs", index=0, at=m.ClassName("A"), default=m.Tuple.make((Int, Str)))


@pytest.mark.parametrize(
    "type_vars, args, expected",
    [
        ((T, U), (Int, Str), (Int, Str)),
        ((T, U), (Int,), (m.Error("Wrong number of TypeVar args"),)),
        ((T,), (runtime.Unpack(m.Tuple.make((), Int)),), (m.Error("Wrong number of TypeVar args"),)),
        ((Vs,), (), (m.Tuple.make(()),)),
        ((Vs,), (Int, Str), (m.Tuple.make((Int, Str)),)),
        ((T, Vs, U), (Int, Str, Bool, Int), (Int, m.Tuple.make((Str, Bool)), Int)),
        ((T, Vs, U), (Int, Str), (Int, m.Tuple.make(()), Str)),
        ((T, Vs, U), (Int,), (m.Error("Wrong number of TypeVar args"),)),
        # An unpack of a tuple of known length is its items
        ((T, Vs), (runtime.Unpack(m.Tuple.make((Int, Str, Bool))),), (Int, m.Tuple.make((Str, Bool)))),
        # One of any length is as many of them as are needed, and is still left over
        ((Vs,), (runtime.Unpack(m.Tuple.make((), Int)),), (m.Tuple.make((), Int),)),
        ((T, Vs, U), (runtime.Unpack(m.Tuple.make((), Int)),), (Int, m.Tuple.make((), Int), Int)),
        ((T, Vs), (Str, Bool, runtime.Unpack(m.Tuple.make((), Int))), (Str, m.Tuple.make((Bool,), Int))),
        ((T, Vs, U), (runtime.Unpack(m.Tuple.make((), Int)), Str), (Int, m.Tuple.make((), Int), Str)),
        # A `TypeVarTuple` could be of no length
        ((Vs,), (runtime.Unpack(Ws),), (m.Tuple.make((), Ws),)),
        ((T, Vs), (Int, runtime.Unpack(Ws)), (Int, m.Tuple.make((), Ws))),
        ((T, Vs), (runtime.Unpack(Ws),), (m.Error("Wrong number of TypeVar args"),)),
        ((T, Vs, U), (Int, runtime.Unpack(Ws)), (m.Error("Wrong number of TypeVar args"),)),
        # Its default is what it is when there are no args left over
        ((T, VsDefault), (Bool,), (Bool, m.Tuple.make((Int, Str)))),
        ((T, VsDefault), (Bool, Bool), (Bool, m.Tuple.make((Bool,)))),
    ],
    ids=helpers.id_repr,
)
def test_bind(
    type_vars: tuple[m.TypeVar | m.TypeVarTuple, ...],
    args: tuple[m.MetaType | runtime.Unpack, ...],
    expected: tuple[m.MetaType, ...],
) -> None:
    assert align.align_type_vars(type_vars, runtime.from_iterable(args)) == expected


def test_default() -> None:
    # Not verified against mypy, which has the default of a `TypeVarTuple` as something else each time
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object)
    for a, expected in [
        (Default, m.Tuple.make((Int, Str))),
        (Default[bool], m.Tuple.make((Int, Str))),  # which Python itself fills in
        (Default[bool, bool], m.Tuple.make((Bool,))),
        (Pre, m.Tuple.make((), m.Any())),
        (Pre[bool], m.Tuple.make(())),
    ]:
        actual = subtype.issubtype(r, m.GetAttr(runtime.convert_and_add(r, s, a), "rest"), expected)
        assert actual is None, repr(actual)
        actual = subtype.issubtype(r, expected, m.GetAttr(runtime.convert_and_add(r, s, a), "rest"))
        assert actual is None, repr(actual)


def test_variance() -> None:
    r, s = helpers.registry(builtins.int, builtins.object)
    pre = runtime.assert_name_class(runtime.convert_and_add(r, s, Pre))
    assert variance.infer_variances(r, pre) == (m.Variance.INVARIANT, m.Variance.INVARIANT)
    # Even where all that mentions it is covariant
    proto = runtime.assert_name_protocol(runtime.convert_and_add(r, s, ProtoShape))
    assert variance.infer_variances(r, proto) == (m.Variance.INVARIANT,)


def test_convert() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    none = m.ClassName("builtins->NoneType")

    name = runtime.assert_name_class(runtime.convert_and_add(r, s, Suf))
    cls = r.get(name)
    ts = m.TypeVarTuple(name="Ts", index=0, at=name)
    t = m.TypeVar(name="T", index=0, at=name, bound=m.ClassName("builtins->object"), variance=m.Variance.INFER_VARIANCE)
    assert cls.type_vars == (ts, t)
    assert cls.fields == (m.Field("last", t), m.Field("rest", m.Tuple.make((), ts)))

    # `Generic[T, Unpack[Ts]]` is the same as `[T, *Ts]`
    name_old = runtime.assert_name_class(runtime.convert_and_add(r, s, Old))
    ts_old = m.TypeVarTuple(name="Ts", index=0, at=name_old)
    assert r.get(name_old).type_vars[1] == ts_old
    assert r.get(name_old).fields[1] == m.Field("rest", m.Tuple.make((), ts_old))

    assert runtime.convert_and_add(r, s, Array[int, *tuple[str, ...]]) == m.Specialized(
        m.ClassName(f"{__name__}->Array"), m.Tuple.make((Int,), Str)
    )
    assert runtime.convert_and_add(r, s, Array[()]) == m.Specialized(m.ClassName(f"{__name__}->Array"), m.Tuple.make())
    assert runtime.convert_and_add(r, s, tuple[()]) == m.Tuple.make(())
    # An unpack of a tuple of known length is its items, and the only item being of any length is the tuple of it
    assert runtime.convert_and_add(r, s, tuple[int, *tuple[str, int]]) == m.Tuple.make((Int, Str, Int))
    assert runtime.convert_and_add(r, s, tuple[*tuple[int, ...]]) == m.Tuple.make((), Int)
    assert runtime.convert_and_add(r, s, tuple[*tuple[int, ...], str]) == m.Tuple.make((), Int, (Str,))

    name_default = runtime.assert_name_class(runtime.convert_and_add(r, s, Default))
    assert r.get(name_default).type_vars[1] == m.TypeVarTuple("Ts", 0, name_default, default=m.Tuple.make((Int, Str)))

    # `*args` is the same however it is unpacked: `*args: *tuple[int, ...]` is `*args: int`
    name_fn = runtime.assert_name_fn(runtime.convert_and_add(r, s, head))
    fn = r.get(name_fn)
    t_fn = dataclasses.replace(t, at=name_fn)
    ts_fn = m.TypeVarTuple(name="Ts", index=0, at=name_fn)
    assert fn.type_vars == (t_fn, ts_fn)
    assert fn.parameters == m.Params(either=(m.Param("x", t_fn),), args=m.Tuple.make((), ts_fn))
    assert fn.returns == m.Tuple.make((), ts_fn, (t_fn,))

    # All that `Callable[[...], None]` takes is positional-only, so none of it is left in `args`
    positional = (m.Param(None, Int),)
    for a, parameters in [
        ("Callable[[int, *tuple[str, ...]], None]", m.Params(positional=positional, args=m.Tuple.make((), Str))),
        (
            "Callable[[*tuple[int, *tuple[str, ...]]], None]",
            m.Params(positional=positional, args=m.Tuple.make((), Str)),
        ),
        (
            "Callable[[int, *tuple[str, ...], int], None]",
            m.Params(positional=positional, args=m.Tuple.make((), Str, (Int,))),
        ),
        ("Callable[[*tuple[int, str]], None]", m.Params(positional=(m.Param(None, Int), m.Param(None, Str)))),
    ]:
        assert runtime.convert_and_add(r, s, evaluate(a)) == m.Callable(parameters=parameters, returns=none)
    for f, args in [
        (fixed, m.Tuple.make((Int, Str))),
        (fixed_many, m.Tuple.make((Int,), Str)),
        (fixed_suffix, m.Tuple.make((), Str, (Int,))),
        (many, m.Tuple.make((), Int)),
    ]:
        fn = r.get(runtime.assert_name_fn(runtime.convert_and_add(r, s, f)))
        assert fn.parameters == m.Params(args=args)


@pytest.mark.parametrize(
    "t, expected",
    [
        ("tuple[*tuple[int, ...], *tuple[str, ...]]", "More than one unpack of any length"),
        ("tuple[*Ts, *Ts]", "More than one unpack of any length"),
        ("Callable[[*tuple[int, ...], *tuple[str, ...]], None]", "More than one unpack of any length"),
        ("tuple[Ts]", "is only valid when it is unpacked"),
    ],
    ids=helpers.id_repr,
)
def test_convert_invalid(t: object, expected: str) -> None:
    r, _ = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    with pytest.raises(errors.SlyPyError, match=expected):
        runtime.convert_and_add(r, runtime.Scope(at=m.FnName("f")), evaluate(t))
