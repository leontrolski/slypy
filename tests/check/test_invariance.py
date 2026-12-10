"""Invariance is each being a subtype of the other, rather than `==` on the metatypes.

That is in `issubtype_class` (type args) and `_issubtype_fields` (settable attributes). So `Any` is compatible both
ways, and the same type built two ways is one type. Comparing both ways also gets a recursive protocol back to the
comparison it started with, which is taken to hold while it is in progress (see `m.Pending`).
"""

from __future__ import annotations
from typing import Any, Protocol, cast
from slypy import metatypes as m, runtime
from slypy.check import subtype

import pytest
from slypy.typeshed import builtins
from tests import helpers


class ProtocolInt(Protocol):
    x: int


class ProtocolOptional(Protocol):
    t: int | str | None


class ConcreteInt:
    x: int


class ConcreteAny:
    x: Any


class ConcreteOptional[T]:
    t: T | None


class ListOfAny(list[Any]): ...


# result: b = cast(a, None)
# `Any` is compatible with everything, wherever it is
_invariance_1: list[int] = cast(list[Any], None)
_invariance_2: list[Any] = cast(list[int], None)
_invariance_3: list[int] = cast(ListOfAny, None)
_invariance_4: ProtocolInt = cast(ConcreteAny, None)
# Specialized, `t` is the nested `(int | str) | None`, which is not `int | str | None`
_invariance_5: ProtocolOptional = cast(ConcreteOptional[int | str], None)
# `int | bool` is `int`
_invariance_6: list[int] = cast(list[int | bool], None)
_invariance_7: list[str] = cast(list[int | bool], None)  # type: ignore[assignment]
# Only one way is not enough
_invariance_8: list[int] = cast(list[bool], None)  # type: ignore[assignment]
_invariance_9: list[bool] = cast(list[int], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (list[Any], list[int], True),
        (list[int], list[Any], True),
        (ListOfAny, list[int], True),
        (ConcreteAny, ProtocolInt, True),
        (ConcreteOptional[int | str], ProtocolOptional, True),
        (list[int | bool], list[int], True),
        (list[int | bool], list[str], False),
        (list[bool], list[int], False),
        (list[int], list[bool], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_invariance_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.list, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_issubtype_invariance_get_attr() -> None:
    # A `GetAttr` is only resolved by `_issubtype`
    r, s = helpers.registry(builtins.int, builtins.list)
    list_ = m.ClassName("builtins->list")
    x = m.GetAttr(runtime.assert_name_class(runtime.convert_and_add(r, s, ConcreteInt)), "x")
    actual = subtype.issubtype(
        r,
        m.Specialized(list_, m.Tuple.make((x,))),
        m.Specialized(list_, m.Tuple.make((m.ClassName("builtins->int"),))),
    )
    assert actual is None, repr(actual)


class ProtocolNext(Protocol):
    next: ProtocolNext


class ProtocolNextOther(Protocol):
    next: ProtocolNextOther


class ConcreteNext:
    next: ConcreteNext


class ProtocolNextProperty(Protocol):
    @property
    def next(self) -> ProtocolNextProperty: ...


class ConcreteNextProperty:
    @property
    def next(self) -> ConcreteNextProperty: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
# Two protocols are the same type when each is a subtype of the other, which here depends on itself
_recursive_1: ProtocolNextOther = cast(ProtocolNext, None)
_recursive_2: list[ProtocolNextOther] = cast(list[ProtocolNext], None)
# A protocol is never a subtype of a class, so `next` cannot be set to what the protocol allows
_recursive_3: ProtocolNext = cast(ConcreteNext, None)  # type: ignore[assignment]
_recursive_4: list[ProtocolNext] = cast(list[ConcreteNext], None)  # type: ignore[assignment]
# Which is fine when it cannot be set
_recursive_5: ProtocolNextProperty = cast(ConcreteNextProperty, None)
_recursive_6: ProtocolNextProperty = cast(ConcreteNext, None)
_recursive_7: ProtocolNext = cast(ConcreteNextProperty, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ProtocolNext, ProtocolNextOther, True),
        (list[ProtocolNext], list[ProtocolNextOther], True),
        (ConcreteNext, ProtocolNext, False),
        (list[ConcreteNext], list[ProtocolNext], False),
        (ConcreteNextProperty, ProtocolNextProperty, True),
        (ConcreteNext, ProtocolNextProperty, True),
        (ConcreteNextProperty, ProtocolNext, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_invariance_recursive_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.list)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
