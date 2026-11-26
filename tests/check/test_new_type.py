"""A `NewType` is a class with what it is a new type of as its only base, see `runtime.convert_new_type`.

So it is a subtype of that, has all of its attributes, and nothing but another `NewType` of it is a subtype of it.
Calling it constructs it from what it is a new type of, as if that was its `__init__`.
"""

from __future__ import annotations
from typing import Any, Callable, Literal, NewType, Protocol, cast

import pytest
from slypy import errors, metatypes as m, runtime
from slypy.typeshed import builtins
from tests import helpers

UserId = NewType("UserId", int)
AdminId = NewType("AdminId", UserId)
OtherId = NewType("OtherId", int)
Point = NewType("Point", tuple[int, int])
Ids = NewType("Ids", list[int])


class ProtocolAdd(Protocol):
    def __add__(self, other: int) -> int: ...


class ProtocolAddUserId(Protocol):
    def __add__(self, other: int) -> UserId: ...


# result: b = cast(a, None)
# A `NewType` is a subtype of what it is a new type of, which is not a subtype of it
_new_type_1: int = cast(UserId, None)
_new_type_2: UserId = cast(int, None)  # type: ignore[assignment]
_new_type_3: UserId = cast(UserId, None)
_new_type_4: UserId = cast(Literal[1], None)  # type: ignore[assignment]
_new_type_5: UserId = cast(bool, None)  # type: ignore[assignment]
_new_type_6: object = cast(UserId, None)
_new_type_7: float = cast(UserId, None)
_new_type_8: str = cast(UserId, None)  # type: ignore[assignment]
# Two of the same type are not the same
_new_type_9: UserId = cast(OtherId, None)  # type: ignore[assignment]
_new_type_10: UserId | OtherId = cast(OtherId, None)
# One can be a new type of another
_new_type_11: UserId = cast(AdminId, None)
_new_type_12: int = cast(AdminId, None)
_new_type_13: AdminId = cast(UserId, None)  # type: ignore[assignment]
_new_type_14: OtherId = cast(AdminId, None)  # type: ignore[assignment]
# Wherever it is
_new_type_15: list[UserId] = cast(list[UserId], None)
_new_type_16: list[int] = cast(list[UserId], None)  # type: ignore[assignment]
_new_type_17: tuple[int, ...] = cast(tuple[UserId, AdminId], None)
_new_type_18: Callable[[UserId], int] = cast(Callable[[int], UserId], None)
_new_type_19: Callable[[int], UserId] = cast(Callable[[UserId], int], None)  # type: ignore[assignment]
_new_type_20: type[int] = cast(type[UserId], None)
_new_type_21: type[UserId] = cast(type[int], None)  # type: ignore[assignment]
# It has the attributes of what it is a new type of
_new_type_22: ProtocolAdd = cast(UserId, None)
_new_type_23: ProtocolAddUserId = cast(UserId, None)  # type: ignore[assignment]
# Which can be a tuple, or a generic class
_new_type_24: tuple[int, int] = cast(Point, None)
_new_type_25: tuple[int, ...] = cast(Point, None)
_new_type_26: tuple[str, int] = cast(Point, None)  # type: ignore[assignment]
_new_type_27: Point = cast(tuple[int, int], None)  # type: ignore[assignment]
_new_type_28: list[int] = cast(Ids, None)
_new_type_29: list[str] = cast(Ids, None)  # type: ignore[assignment]
_new_type_30: Ids = cast(list[int], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (UserId, int, True),
        (int, UserId, False),
        (UserId, UserId, True),
        (Literal[1], UserId, False),
        (bool, UserId, False),
        (UserId, object, True),
        (UserId, float, True),
        (UserId, str, False),
        (OtherId, UserId, False),
        (OtherId, UserId | OtherId, True),
        (AdminId, UserId, True),
        (AdminId, int, True),
        (UserId, AdminId, False),
        (AdminId, OtherId, False),
        (list[UserId], list[UserId], True),
        (list[UserId], list[int], False),
        (tuple[UserId, AdminId], tuple[int, ...], True),
        (Callable[[int], UserId], Callable[[UserId], int], True),
        (Callable[[UserId], int], Callable[[int], UserId], False),
        (type[UserId], type[int], True),
        (type[int], type[UserId], False),
        (UserId, ProtocolAdd, True),
        (UserId, ProtocolAddUserId, False),
        (Point, tuple[int, int], True),
        (Point, tuple[int, ...], True),
        (Point, tuple[str, int], False),
        (tuple[int, int], Point, False),
        (Ids, list[int], True),
        (Ids, list[str], False),
        (list[int], Ids, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_new_type_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = a
# Calling a `NewType` constructs it from what it is a new type of
_new_type_call_1: Callable[[int], UserId] = UserId
_new_type_call_2: Callable[[int], int] = UserId
_new_type_call_3: Callable[[bool], UserId] = UserId
_new_type_call_4: Callable[[str], UserId] = UserId  # type: ignore[assignment]
_new_type_call_5: Callable[[], UserId] = UserId  # type: ignore[assignment]
_new_type_call_6: Callable[[int], AdminId] = UserId  # type: ignore[assignment]
# Which for a new type of another is that one
_new_type_call_7: Callable[[UserId], AdminId] = AdminId
_new_type_call_8: Callable[[int], AdminId] = AdminId  # type: ignore[assignment]
_new_type_call_9: Callable[[tuple[int, int]], Point] = Point
_new_type_call_10: Callable[[int, int], Point] = Point  # type: ignore[assignment]
_new_type_call_11: Callable[[list[int]], Ids] = Ids
_new_type_call_12: Callable[[list[str]], Ids] = Ids  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[UserId], Callable[[int], UserId], True),
        (type[UserId], Callable[[int], int], True),
        (type[UserId], Callable[[bool], UserId], True),
        (type[UserId], Callable[[str], UserId], False),
        (type[UserId], Callable[[], UserId], False),
        (type[UserId], Callable[[int], AdminId], False),
        (type[AdminId], Callable[[UserId], AdminId], True),
        (type[AdminId], Callable[[int], AdminId], False),
        (type[Point], Callable[[tuple[int, int]], Point], True),
        (type[Point], Callable[[int, int], Point], False),
        (type[Ids], Callable[[list[int]], Ids], True),
        (type[Ids], Callable[[list[str]], Ids], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_new_type_call_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.list, builtins.object, builtins.tuple)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: return a.attr
def _new_type_attr_1(a: UserId) -> Callable[[int], int]:
    return a.__add__


def _new_type_attr_2(a: UserId) -> Callable[[int], UserId]:
    return a.__add__  # type: ignore[return-value]


@pytest.mark.parametrize(
    "b, expected",
    [
        (Callable[[int], int], True),
        (Callable[[int], UserId], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_new_type_attr(b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.object)
    actual = helpers.issubtype_attr(r, s, UserId, "__add__", b)
    assert (actual is None) == expected, repr(actual)


def test_new_type_supertype() -> None:
    # Only a class can be what a `NewType` is of, mypy has "Argument 2 to NewType(...) must be subclassable" for the
    # rest of these, and "NewType cannot be used with protocol classes"
    r, s = helpers.registry(builtins.int, builtins.str)
    for bad in (int | str, Literal[1], ProtocolAdd, Callable[[int], int], Any):
        with pytest.raises(errors.SlyPyError):
            runtime.convert_and_add(r, s, NewType("Bad", bad))
    assert m.ClassName("tests.check.test_new_type->Bad") not in r
