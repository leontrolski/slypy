"""A `m.Tuple` is either of known length (`tuple[int, str]`) or of any length (`tuple[int, ...]`).

The latter is the union of the former of every length. It is not the name of a class: a bare `tuple` is the `m.Tuple`
that is `tuple[Any, ...]`, and a class can have a `m.Tuple` as a base. Its methods are those of the typeshed's `tuple`,
which is one of any length. `concrete.concrete` says more of one of known length: what
its `__len__` is, and what it is constructed from.

Calling the class of a tuple constructs one: from a tuple of the same length when its length is known, as an iterable
could be of any length, and from any iterable (or nothing) when it is not.
"""

from __future__ import annotations
from typing import Any, Callable, Protocol, cast

import pytest
from slypy import check, metatypes as m, runtime
from slypy.typeshed import builtins
from slypy.typeshed.typing import Iterable
from tests import helpers


class ProtocolGetItem[T](Protocol):
    def __getitem__(self, key: int, /) -> T: ...


class IntPair(tuple[int, int]): ...


class Bare(tuple): ...  # type: ignore[type-arg]


class Pair[T](tuple[T, T]): ...


class Ints(tuple[int, ...]): ...


class Handler[T](tuple[Callable[[T], None]]): ...


def first[T](xs: tuple[T, ...]) -> T:
    return xs[0]


# result: b = cast(a, None)
# A tuple of any length is the union of the tuples of every length
_tuple_1: tuple[int, ...] = cast(tuple[int, int], None)
_tuple_2: tuple[int | str, ...] = cast(tuple[int, str], None)
_tuple_3: tuple[int, ...] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_4: tuple[int, int] = cast(tuple[int, ...], None)  # type: ignore[assignment]
_tuple_5: tuple[tuple[int, ...], ...] = cast(tuple[tuple[int], tuple[int, int]], None)
# `tuple[Any, ...]` is compatible with every tuple, in both directions
_tuple_6: tuple[Any, ...] = cast(tuple[int, int], None)
_tuple_7: tuple[int, int] = cast(tuple[Any, ...], None)
_tuple_8: tuple[int, int] = cast(tuple[int | Any, ...], None)  # type: ignore[assignment]
# A bare `tuple` is `tuple[Any, ...]`, which `strict` only allows with `type-arg` ignored
_tuple_9: tuple = cast(tuple[int, int], None)  # type: ignore[type-arg]
_tuple_10: tuple[int, int] = cast(tuple, None)  # type: ignore[type-arg]
_tuple_11: int = cast(tuple, None)  # type: ignore[type-arg, assignment]
# A tuple can be subclassed (which is all a `NamedTuple` is)
_tuple_12: tuple[int, int] = cast(IntPair, None)
_tuple_13: tuple[str, int] = cast(IntPair, None)  # type: ignore[assignment]
_tuple_14: tuple[int, ...] = cast(IntPair, None)
_tuple_15: tuple = cast(IntPair, None)  # type: ignore[type-arg]
_tuple_16: IntPair = cast(tuple[int, int], None)  # type: ignore[assignment]
_tuple_17: ProtocolGetItem[int] = cast(IntPair, None)
_tuple_18: ProtocolGetItem[str] = cast(IntPair, None)  # type: ignore[assignment]
_tuple_19: tuple[int, int] = cast(Bare, None)
_tuple_20: int = cast(Bare, None)  # type: ignore[assignment]
# Its type vars are those of the tuple, see DISAGREE_TUPLE_VARIANCE below
_tuple_21: tuple[int, int] = cast(Pair[int], None)
_tuple_22: tuple[str, str] = cast(Pair[int], None)  # type: ignore[assignment]
_tuple_23: Pair[int | str] = cast(Pair[int], None)  # type: ignore[assignment]
_tuple_24: Pair[int] = cast(Pair[int | str], None)  # type: ignore[assignment]
_tuple_25: Handler[int] = cast(Handler[int | str], None)  # type: ignore[assignment]
_tuple_26: Handler[int | str] = cast(Handler[int], None)  # type: ignore[assignment]
# Each element of a tuple of known length is a bound of the type var of one of any length
_tuple_27: Callable[[tuple[int, int]], int] = first
_tuple_28: Callable[[tuple[int, str]], object] = first
_tuple_29: Callable[[tuple[int, str]], int] = first  # type: ignore[assignment]

DISAGREE_TUPLE_VARIANCE = pytest.mark.xfail(
    reason="DISAGREE: mypy infers the type var of a tuple subclass as invariant, as the typeshed's `tuple.__lt__` "
    "takes a `tuple[_T_co, ...]`, we infer it from the elements of the tuple, so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (tuple[int, int], tuple[int, ...], True),
        (tuple[int, str], tuple[int | str, ...], True),
        (tuple[int, str], tuple[int, ...], False),
        (tuple[int, ...], tuple[int, int], False),
        (tuple[tuple[int], tuple[int, int]], tuple[tuple[int, ...], ...], True),
        (tuple[int, int], tuple[Any, ...], True),
        (tuple[Any, ...], tuple[int, int], True),
        (tuple[int | Any, ...], tuple[int, int], False),
        (tuple[int, int], tuple, True),
        (tuple, tuple[int, int], True),
        (tuple, int, False),
        (IntPair, tuple[int, int], True),
        (IntPair, tuple[str, int], False),
        (IntPair, tuple[int, ...], True),
        (IntPair, tuple, True),
        (tuple[int, int], IntPair, False),
        (IntPair, ProtocolGetItem[int], True),
        (IntPair, ProtocolGetItem[str], False),
        (Bare, tuple[int, int], True),
        (Bare, int, False),
        (Pair[int], tuple[int, int], True),
        (Pair[int], tuple[str, str], False),
        pytest.param(Pair[int], Pair[int | str], False, marks=DISAGREE_TUPLE_VARIANCE),
        (Pair[int | str], Pair[int], False),
        pytest.param(Handler[int | str], Handler[int], False, marks=DISAGREE_TUPLE_VARIANCE),
        (Handler[int], Handler[int | str], False),
        (first, Callable[[tuple[int, int]], int], True),
        (first, Callable[[tuple[int, str]], object], True),
        (first, Callable[[tuple[int, str]], int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_tuples_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType, builtins.tuple)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = cast(a, None)
_tuple_empty_1: tuple[int, ...] = cast(tuple[()], None)
_tuple_empty_2: tuple[()] = cast(tuple[Any, ...], None)
_tuple_empty_3: tuple[()] = cast(tuple[int, ...], None)  # type: ignore[assignment]
_tuple_empty_4: tuple[int] = cast(tuple[()], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (m.Tuple(()), tuple[int, ...], True),
        (tuple[Any, ...], m.Tuple(()), True),
        (tuple[int, ...], m.Tuple(()), False),
        (m.Tuple(()), tuple[int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_tuples_empty(a: object, b: object, expected: bool) -> None:
    # `runtime` cannot convert `tuple[()]`, as it has no args
    r, s = helpers.registry(builtins.int, builtins.object)
    a_meta = a if isinstance(a, m.Tuple) else runtime.convert_and_add(r, s, a)
    b_meta = b if isinstance(b, m.Tuple) else runtime.convert_and_add(r, s, b)
    actual = check.issubtype(r, a_meta, b_meta)
    assert (actual is None) == expected, repr(actual)


# result: b = a
# A subclass of a tuple of known length is constructed from a tuple of that length
_tuple_call_1: Callable[[tuple[int, int]], IntPair] = IntPair
_tuple_call_2: Callable[[tuple[int, int]], tuple[int, int]] = IntPair
_tuple_call_3: Callable[[IntPair], IntPair] = IntPair
_tuple_call_4: Callable[[tuple[int, str]], IntPair] = IntPair  # type: ignore[assignment]
_tuple_call_5: Callable[[int, int], IntPair] = IntPair  # type: ignore[assignment]
# Which solves its type vars
_tuple_call_6: Callable[[tuple[int, int]], Pair[int]] = Pair
_tuple_call_7: Callable[[tuple[int, str]], Pair[int | str]] = Pair
_tuple_call_8: Callable[[tuple[int, int]], Pair[str]] = Pair  # type: ignore[assignment]
_tuple_call_9: Callable[[tuple[int, int]], Pair[int]] = Pair[int]
_tuple_call_10: Callable[[tuple[str, str]], Pair[int]] = Pair[int]  # type: ignore[assignment]
# One of any length is constructed from any iterable, or from nothing
_tuple_call_11: Callable[[Iterable[int]], Ints] = Ints
_tuple_call_12: Callable[[list[int]], Ints] = Ints
_tuple_call_13: Callable[[tuple[int, int]], Ints] = Ints
_tuple_call_14: Callable[[], Ints] = Ints
_tuple_call_15: Callable[[Iterable[str]], Ints] = Ints  # type: ignore[assignment]
_tuple_call_16: Callable[[], Bare] = Bare
# See DISAGREE_TUPLE_ITERABLE below
_tuple_call_17: Callable[[Iterable[int]], IntPair] = IntPair
_tuple_call_18: Callable[[], IntPair] = IntPair

DISAGREE_TUPLE_ITERABLE = pytest.mark.xfail(
    reason="DISAGREE: mypy constructs a subclass of a tuple of known length from any iterable (or nothing), as the "
    "typeshed's `tuple.__new__` does. We only construct it from a tuple of that length (like `ty`), so these are `False`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[IntPair], Callable[[tuple[int, int]], IntPair], True),
        (type[IntPair], Callable[[tuple[int, int]], tuple[int, int]], True),
        (type[IntPair], Callable[[IntPair], IntPair], True),
        (type[IntPair], Callable[[tuple[int, str]], IntPair], False),
        (type[IntPair], Callable[[int, int], IntPair], False),
        (type[Pair], Callable[[tuple[int, int]], Pair[int]], True),
        (type[Pair], Callable[[tuple[int, str]], Pair[int | str]], True),
        (type[Pair], Callable[[tuple[int, int]], Pair[str]], False),
        (type[Pair[int]], Callable[[tuple[int, int]], Pair[int]], True),
        (type[Pair[int]], Callable[[tuple[str, str]], Pair[int]], False),
        (type[Ints], Callable[[Iterable[int]], Ints], True),
        (type[Ints], Callable[[list[int]], Ints], True),
        (type[Ints], Callable[[tuple[int, int]], Ints], True),
        (type[Ints], Callable[[], Ints], True),
        (type[Ints], Callable[[Iterable[str]], Ints], False),
        (type[Bare], Callable[[], Bare], True),
        pytest.param(type[IntPair], Callable[[Iterable[int]], IntPair], True, marks=DISAGREE_TUPLE_ITERABLE),
        pytest.param(type[IntPair], Callable[[], IntPair], True, marks=DISAGREE_TUPLE_ITERABLE),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_tuple_call_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object, builtins.tuple, Iterable)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = a
# The class of a tuple is called in the same way
_tuple_class_1: Callable[[tuple[int, str]], tuple[int, str]] = tuple[int, str]
_tuple_class_2: Callable[[tuple[int, str]], tuple[int | str, ...]] = tuple[int, str]
_tuple_class_3: Callable[[tuple[int, int]], tuple[int, str]] = tuple[int, str]  # type: ignore[assignment]
_tuple_class_4: Callable[[tuple[int, str]], tuple[int, int]] = tuple[int, str]  # type: ignore[assignment]
_tuple_class_5: Callable[[Iterable[int | str]], tuple[int, str]] = tuple[int, str]  # type: ignore[assignment]
_tuple_class_6: Callable[[], tuple[int, str]] = tuple[int, str]  # type: ignore[assignment]
_tuple_class_7: Callable[[Iterable[int]], tuple[int, ...]] = tuple[int, ...]
_tuple_class_8: Callable[[tuple[int, int]], tuple[int, ...]] = tuple[int, ...]
_tuple_class_9: Callable[[], tuple[int, ...]] = tuple[int, ...]
_tuple_class_10: Callable[[Iterable[str]], tuple[int, ...]] = tuple[int, ...]  # type: ignore[assignment]
_tuple_class_11: Callable[[Iterable[int]], tuple[str, ...]] = tuple[int, ...]  # type: ignore[assignment]
_tuple_class_12: Callable[[tuple[int, str]], tuple[int, ...]] = tuple[int, ...]  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[tuple[int, str]], Callable[[tuple[int, str]], tuple[int, str]], True),
        (type[tuple[int, str]], Callable[[tuple[int, str]], tuple[int | str, ...]], True),
        (type[tuple[int, str]], Callable[[tuple[int, int]], tuple[int, str]], False),
        (type[tuple[int, str]], Callable[[tuple[int, str]], tuple[int, int]], False),
        (type[tuple[int, str]], Callable[[Iterable[int | str]], tuple[int, str]], False),
        (type[tuple[int, str]], Callable[[], tuple[int, str]], False),
        (type[tuple[int, ...]], Callable[[Iterable[int]], tuple[int, ...]], True),
        (type[tuple[int, ...]], Callable[[tuple[int, int]], tuple[int, ...]], True),
        (type[tuple[int, ...]], Callable[[], tuple[int, ...]], True),
        (type[tuple[int, ...]], Callable[[Iterable[str]], tuple[int, ...]], False),
        (type[tuple[int, ...]], Callable[[Iterable[int]], tuple[str, ...]], False),
        (type[tuple[int, ...]], Callable[[tuple[int, str]], tuple[int, ...]], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_tuple_class(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.tuple, Iterable)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = a
# The class object has the methods of a tuple unbound, like any other class
_tuple_method_1: Callable[[IntPair], int] = IntPair.__len__
_tuple_method_2: Callable[[tuple[int, int]], int] = IntPair.__len__
_tuple_method_3: Callable[[tuple[int, str]], int] = IntPair.__len__  # type: ignore[assignment]
_tuple_method_4: Callable[[IntPair, int], int] = IntPair.__getitem__
_tuple_method_5: Callable[[IntPair, int], str] = IntPair.__getitem__  # type: ignore[assignment]
_tuple_method_6: Callable[[], int] = IntPair((1, 2)).__len__
_tuple_method_7: Callable[[IntPair], int] = IntPair((1, 2)).__len__  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (type[IntPair], "__len__", Callable[[IntPair], int], True),
        (type[IntPair], "__len__", Callable[[tuple[int, int]], int], True),
        (type[IntPair], "__len__", Callable[[tuple[int, str]], int], False),
        (type[IntPair], "__getitem__", Callable[[IntPair, int], int], True),
        (type[IntPair], "__getitem__", Callable[[IntPair, int], str], False),
        (IntPair, "__len__", Callable[[], int], True),
        (IntPair, "__len__", Callable[[IntPair], int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_tuple_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.tuple)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


def test_convert_tuple() -> None:
    r, s = helpers.registry(builtins.int, builtins.object)
    int_ = m.ClassName("builtins->int")
    assert runtime.convert_and_add(r, s, tuple) == m.Tuple(m.Any())
    assert r.get(runtime.assert_name_class(runtime.convert_and_add(r, s, IntPair))).bases == (m.Tuple((int_, int_)),)
    assert r.get(runtime.assert_name_class(runtime.convert_and_add(r, s, Bare))).bases == (m.Tuple(m.Any()),)
