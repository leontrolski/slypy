from __future__ import annotations
from typing import Any, Callable, Literal, Never, Protocol, cast
from slypy import metatypes as m
from slypy.check import subtype

import pytest
from slypy.typeshed import builtins
from tests import helpers


class A: ...


class B: ...


# Check everything aligns with mypy, TBH, I'm not totally confident mypy is correct
# result: b = cast(a, None)
_true: int | str = cast(int, None)
_false: int = cast(int | str, None)  # type: ignore[assignment]
_true_27: A = cast(A, None)
_false_28: B = cast(A, None)  # type: ignore[assignment]
_true_29: int = cast(Literal[1], None)
_true_30: Literal[1] = cast(Literal[1], None)
_true_31: Literal[1, 2] = cast(Literal[1], None)
_true_32: Literal[1, 2] = cast(Literal[1, 2], None)
_true_33: Literal[1, 2, 4] = cast(Literal[1, 2], None)
_false_34: Literal[1, 2] = cast(Literal[1, 2, 4], None)  # type: ignore[assignment]
_false_35: Literal[1] = cast(Literal[1, 2], None)  # type: ignore[assignment]
_false_36: Literal[1] = cast(int, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (A, A, True),
        (A, B, False),
        (Literal[1], int, True),
        (Literal[1], Literal[1], True),
        (Literal[1], Literal[1, 2], True),
        (Literal[1, 2], Literal[1, 2], True),
        (Literal[1, 2], Literal[1, 2, 4], True),
        (Literal[1, 2, 4], Literal[1, 2], False),
        (Literal[1, 2], Literal[1], False),
        (int, Literal[1], False),
        (int, int | str, True),
        (int | str, int, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected


class X: ...


class Y(int, X): ...


class Z(Y): ...


_inheritance_1: Y = cast(X, None)  # type: ignore[assignment]
_inheritance_2: X = cast(Y, None)
_inheritance_3: Z = cast(X, None)  # type: ignore[assignment]
_inheritance_4: X = cast(Z, None)
_object_1: object = cast(Z, None)
_object_2: object = cast(object, None)
_object_3: Z = cast(object, None)  # type: ignore[assignment]
_never_1: Never = cast(Z, None)  # type: ignore[assignment]
_never_2: Never = cast(Never, None)
_never_3: Z = cast(Never, None)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (X, Y, False),
        (Y, X, True),
        (X, Z, False),
        (Z, X, True),
        (Z, object, True),
        (object, object, True),
        (object, Z, False),
        (Z, Never, False),
        (Never, Never, True),
        (Never, Z, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_inheritance_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry()
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected


class ProtocolF(Protocol):
    def f(self) -> int: ...


def to_int() -> int:
    return 1


# result: b = cast(a, None)
# Everything is a subtype of `object`, not only classes
_object_4: object = cast(tuple[int, str], None)
_object_5: object = cast(tuple[int, ...], None)
_object_6: object = cast(Callable[[int], int], None)
_object_7: object = to_int
_object_8: object = cast(type[X], None)
_object_9: object = cast(Literal[1], None)
_object_10: object = cast(ProtocolF, None)
_object_11: object = cast(int | tuple[int], None)
_object_12: object = cast(Never, None)
_object_13: object = cast(Any, None)
_object_14: int | object = cast(tuple[int], None)
_object_15: tuple[object, ...] = cast(tuple[tuple[int], ...], None)
_object_16: Callable[[], object] = cast(Callable[[], type[X]], None)
_object_17: tuple[int] = cast(object, None)  # type: ignore[assignment]
_object_18: Callable[[int], int] = cast(object, None)  # type: ignore[assignment]
_object_19: type[X] = cast(object, None)  # type: ignore[assignment]
_object_20: ProtocolF = cast(object, None)  # type: ignore[assignment]
_object_21: Callable[[object], int] = cast(Callable[[tuple[int]], int], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (tuple[int, str], object, True),
        (tuple[int, ...], object, True),
        (Callable[[int], int], object, True),
        (to_int, object, True),
        (type[X], object, True),
        (Literal[1], object, True),
        (ProtocolF, object, True),
        (int | tuple[int], object, True),
        (Never, object, True),
        (Any, object, True),
        (tuple[int], int | object, True),
        (tuple[tuple[int], ...], tuple[object, ...], True),
        (Callable[[], type[X]], Callable[[], object], True),
        (object, tuple[int], False),
        (object, Callable[[int], int], False),
        (object, type[X], False),
        (object, ProtocolF, False),
        (Callable[[tuple[int]], int], Callable[[object], int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_object_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_issubtype_object_unknown() -> None:
    # `Unknown` is still not a subtype of anything
    actual = subtype.issubtype(m.Registry(), m.Unknown(), m.ClassName("builtins->object"))
    assert repr(actual) == "Unknown is Unknown"
