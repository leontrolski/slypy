"""A `m.TypeAlias` (`type X = ...`) is the type that the registry has for it, which `_issubtype` looks up as it gets to it.

That is so that an alias can mention itself. Comparing a recursive alias gets back to the comparison that it started
with, which is taken to hold while it is in progress (see `m.Pending`), the same as for a recursive protocol.

An alias that is assigned (`X = int | str`) is not a `TypeAliasType` at runtime, only the type that was assigned.
"""

from __future__ import annotations
from typing import Callable, Protocol, cast

import pytest
from slypy import errors
from slypy.typeshed import builtins
from tests import helpers

type IntOrStr = int | str
type IntOrStrOrNone = IntOrStr | None
type LinkedList = tuple[int, LinkedList | None]
type LinkedListOther = tuple[int, LinkedListOther | None]
type LinkedListStr = tuple[str, LinkedListStr | None]
type Nested = int | list[Nested]
type NestedOther = int | list[NestedOther]
type Pair[T] = tuple[T, T]


class Reader[T]:
    def read(self) -> T: ...  # type: ignore[empty-body]

    def mode(self) -> IntOrStr:
        return 1


class ProtocolMode(Protocol):
    def mode(self) -> int | str: ...


class ProtocolNext(Protocol):
    def next(self) -> LinkedList: ...


class ConcreteNext:
    def next(self) -> tuple[int, None]:
        return 1, None


class ConcreteNextStr:
    def next(self) -> tuple[str, None]:
        return "", None


def identity[T](x: T) -> T:
    return x


# result: b = cast(a, None), or b = a for a function
# An alias is the type that it is an alias of
_alias_1: IntOrStr = cast(int, None)
_alias_2: IntOrStr = cast(int | str, None)
_alias_3: int | str = cast(IntOrStr, None)
_alias_4: int = cast(IntOrStr, None)  # type: ignore[assignment]
_alias_5: IntOrStr = cast(list[int], None)  # type: ignore[assignment]
# Wherever it is
_alias_6: list[IntOrStr] = cast(list[int | str], None)
_alias_7: list[IntOrStr] = cast(list[int], None)  # type: ignore[assignment]
_alias_8: tuple[IntOrStr, ...] = cast(tuple[int, str], None)
_alias_9: Callable[[int], IntOrStr] = cast(Callable[[IntOrStr], int], None)
_alias_10: Callable[[IntOrStr], int] = cast(Callable[[int], int], None)  # type: ignore[assignment]
_alias_11: Callable[[IntOrStr], IntOrStr] = identity
_alias_12: Callable[[IntOrStr], int] = identity  # type: ignore[assignment]
# Including in another alias
_alias_13: IntOrStrOrNone = cast(IntOrStr, None)
_alias_14: IntOrStr = cast(IntOrStrOrNone, None)  # type: ignore[assignment]
_alias_15: int | str | None = cast(IntOrStrOrNone, None)
# Or in a class, where it is looked up to infer the variance of `T`
_alias_16: Reader[int] = cast(Reader[bool], None)
_alias_17: Reader[bool] = cast(Reader[int], None)  # type: ignore[assignment]
_alias_18: ProtocolMode = cast(Reader[int], None)
# An alias can mention itself
_alias_19: LinkedList = cast(LinkedList, None)
_alias_20: LinkedList = cast(tuple[int, None], None)
_alias_21: LinkedList = cast(tuple[int, tuple[int, None]], None)
_alias_22: LinkedList = cast(tuple[int, tuple[str, None]], None)  # type: ignore[assignment]
_alias_23: tuple[int, None] = cast(LinkedList, None)  # type: ignore[assignment]
_alias_24: tuple[int, object] = cast(LinkedList, None)
_alias_25: ProtocolNext = cast(ConcreteNext, None)
_alias_26: ProtocolNext = cast(ConcreteNextStr, None)  # type: ignore[assignment]
# Two that are the same but for their name are the same type
_alias_27: LinkedListOther = cast(LinkedList, None)
_alias_28: LinkedListStr = cast(LinkedList, None)  # type: ignore[assignment]
_alias_29: list[LinkedListOther] = cast(list[LinkedList], None)
# It can mention itself inside of an invariant type
_alias_30: Nested = cast(int, None)
_alias_31: Nested = cast(list[Nested], None)
_alias_32: Nested = cast(list[int], None)  # type: ignore[assignment]
_alias_33: Nested = cast(list[list[Nested]], None)  # type: ignore[assignment]
_alias_34: NestedOther = cast(Nested, None)
_alias_35: list[NestedOther] = cast(list[Nested], None)
# An alias with type vars, see FUTURE_GENERIC_ALIAS below
_alias_36: Pair[int] = cast(tuple[int, int], None)

FUTURE_GENERIC_ALIAS = pytest.mark.xfail(
    raises=errors.SlyPyError,
    reason="FUTURE: `runtime` cannot convert an alias with type vars",
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (int, IntOrStr, True),
        (int | str, IntOrStr, True),
        (IntOrStr, int | str, True),
        (IntOrStr, int, False),
        (list[int], IntOrStr, False),
        (list[int | str], list[IntOrStr], True),
        (list[int], list[IntOrStr], False),
        (tuple[int, str], tuple[IntOrStr, ...], True),
        (Callable[[IntOrStr], int], Callable[[int], IntOrStr], True),
        (Callable[[int], int], Callable[[IntOrStr], int], False),
        (identity, Callable[[IntOrStr], IntOrStr], True),
        (identity, Callable[[IntOrStr], int], False),
        (IntOrStr, IntOrStrOrNone, True),
        (IntOrStrOrNone, IntOrStr, False),
        (IntOrStrOrNone, int | str | None, True),
        (Reader[bool], Reader[int], True),
        (Reader[int], Reader[bool], False),
        (Reader[int], ProtocolMode, True),
        (LinkedList, LinkedList, True),
        (tuple[int, None], LinkedList, True),
        (tuple[int, tuple[int, None]], LinkedList, True),
        (tuple[int, tuple[str, None]], LinkedList, False),
        (LinkedList, tuple[int, None], False),
        (LinkedList, tuple[int, object], True),
        (ConcreteNext, ProtocolNext, True),
        (ConcreteNextStr, ProtocolNext, False),
        (LinkedList, LinkedListOther, True),
        (LinkedList, LinkedListStr, False),
        (list[LinkedList], list[LinkedListOther], True),
        (int, Nested, True),
        (list[Nested], Nested, True),
        (list[int], Nested, False),
        (list[list[Nested]], Nested, False),
        (Nested, NestedOther, True),
        (list[Nested], list[NestedOther], True),
        pytest.param(tuple[int, int], Pair[int], True, marks=FUTURE_GENERIC_ALIAS),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_aliases_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
