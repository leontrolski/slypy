"""Types that have two spellings are the same type, and two literals that are `==` are not.

A class with a known set of values (`None`, `bool`, an enum) is the union of their literals, see `_literals`. The
members of an enum are the read-only class variables that `runtime` gives it.

`float` also means `int`, see `_PROMOTIONS`.
"""

from __future__ import annotations
import enum
from typing import Literal, Protocol, cast

import pytest
from slypy import metatypes as m, runtime
from slypy.check import subtype
from slypy.typeshed import builtins
from tests import helpers


class Color(enum.Enum):
    RED = 1
    BLUE = 2


class Shape(enum.Enum):
    SQUARE = 1


class Number(enum.IntEnum):
    ONE = 1
    TWO = 2


class MyInt(int): ...


class ProtocolRed(Protocol):
    @property
    def RED(self) -> Literal[Color.RED]: ...


# result: b = cast(a, None)
# `True == 1` in Python, but they are not the same literal
_equivalence_1: Literal[1] = cast(Literal[True], None)  # type: ignore[assignment]
_equivalence_2: Literal[True] = cast(Literal[1], None)  # type: ignore[assignment]
_equivalence_3: Literal[False] = cast(Literal[0], None)  # type: ignore[assignment]
_equivalence_4: Literal[1] = cast(Literal[Number.ONE], None)  # type: ignore[assignment]
_equivalence_5: Literal[True] = cast(Literal[True], None)
_equivalence_6: int = cast(Literal[True], None)
# `Literal[None]` is `None`
_equivalence_7: Literal[None] = None
_equivalence_8: None = _equivalence_7
_equivalence_9: Literal[None, 1] = None
_equivalence_10: Literal[1] = None  # type: ignore[assignment]
_equivalence_11: list[Literal[None]] = cast(list[None], None)
# A `bool` is the union of its literals
_equivalence_12: Literal[True, False] = cast(bool, None)
_equivalence_13: Literal[True] = cast(bool, None)  # type: ignore[assignment]
_equivalence_14: Literal[True] | int = cast(bool, None)
_equivalence_15: Literal[True] | str = cast(bool, None)  # type: ignore[assignment]
_equivalence_16: Literal[True, False] | str = cast(bool, None)
_equivalence_17: Literal[True, False, None] = cast(bool | None, None)
_equivalence_18: Literal[True, False, 1] = cast(int, None)  # type: ignore[assignment]
_equivalence_19: list[Literal[True, False]] = cast(list[bool], None)
_equivalence_20: list[Literal[True]] = cast(list[bool], None)  # type: ignore[assignment]
# As is an enum
_equivalence_21: Literal[Color.RED, Color.BLUE] = cast(Color, None)
_equivalence_22: Literal[Color.RED] = cast(Color, None)  # type: ignore[assignment]
_equivalence_23: Literal[Color.RED, Shape.SQUARE] = cast(Color, None)  # type: ignore[assignment]
_equivalence_24: Literal[Color.RED, Color.BLUE, None] = cast(Color | None, None)
_equivalence_25: Color = cast(Literal[Color.RED, Color.BLUE], None)
_equivalence_26: Literal[Number.ONE, Number.TWO] = cast(Number, None)
_equivalence_27: Literal[1, 2] = cast(Number, None)  # type: ignore[assignment]
_equivalence_28: int = cast(Number, None)
# Even with a single member, see DISAGREE_SINGLE_MEMBER below
_equivalence_29: Literal[Shape.SQUARE] | None = cast(Shape, None)
_equivalence_30: Literal[Shape.SQUARE] = cast(Shape, None)  # type: ignore[assignment]
# `float` also means `int`, and `complex` also means `float`
_equivalence_31: float = cast(int, None)
_equivalence_32: float = cast(Literal[1], None)
_equivalence_33: float = cast(bool, None)
_equivalence_34: float = cast(MyInt, None)
_equivalence_35: complex = cast(int, None)
_equivalence_36: complex = cast(float, None)
_equivalence_37: int = cast(float, None)  # type: ignore[assignment]
_equivalence_38: float = cast(complex, None)  # type: ignore[assignment]
_equivalence_39: float = cast(str, None)  # type: ignore[assignment]
_equivalence_40: float = cast(int | float, None)
_equivalence_41: type[float] = cast(type[int], None)
_equivalence_42: tuple[float, ...] = cast(tuple[int, ...], None)
# Which is not inheritance
_equivalence_43: list[float] = cast(list[int], None)  # type: ignore[assignment]
_equivalence_44: list[float] = cast(list[int | float], None)


DISAGREE_SINGLE_MEMBER = pytest.mark.xfail(
    reason="DISAGREE: mypy only has an enum be the union of its literals when it is compared to a union, "
    "which the only literal of an enum with a single member is not, so this is `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Literal[True], Literal[1], False),
        (Literal[1], Literal[True], False),
        (Literal[0], Literal[False], False),
        (Literal[Number.ONE], Literal[1], False),
        (Literal[True], Literal[True], True),
        (Literal[True], int, True),
        (None, Literal[None], True),
        (Literal[None], None, True),
        (None, Literal[None, 1], True),
        (None, Literal[1], False),
        (list[None], list[Literal[None]], True),
        (bool, Literal[True, False], True),
        (bool, Literal[True], False),
        (bool, Literal[True] | int, True),
        (bool, Literal[True] | str, False),
        (bool, Literal[True, False] | str, True),
        (bool | None, Literal[True, False, None], True),
        (int, Literal[True, False, 1], False),
        (list[bool], list[Literal[True, False]], True),
        (list[bool], list[Literal[True]], False),
        (Color, Literal[Color.RED, Color.BLUE], True),
        (Color, Literal[Color.RED], False),
        (Color, Literal[Color.RED, Shape.SQUARE], False),
        (Color | None, Literal[Color.RED, Color.BLUE, None], True),
        (Literal[Color.RED, Color.BLUE], Color, True),
        (Number, Literal[Number.ONE, Number.TWO], True),
        (Number, Literal[1, 2], False),
        (Number, int, True),
        (Shape, Literal[Shape.SQUARE] | None, True),
        pytest.param(Shape, Literal[Shape.SQUARE], False, marks=DISAGREE_SINGLE_MEMBER),
        (int, float, True),
        (Literal[1], float, True),
        (bool, float, True),
        (MyInt, float, True),
        (int, complex, True),
        (float, complex, True),
        (float, int, False),
        (complex, float, False),
        (str, float, False),
        (int | float, float, True),
        (type[int], type[float], True),
        (tuple[int, ...], tuple[float, ...], True),
        (list[int], list[float], False),
        (list[int | float], list[float], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_equivalences_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(
        builtins.int, builtins.bool, builtins.str, builtins.list, builtins.object, builtins.NoneType
    )
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = a
# The members of an enum are its literals
_enum_member_1: Literal[Color.RED] = Color.RED
_enum_member_2: Literal[Color.BLUE] = Color.RED  # type: ignore[assignment]
_enum_member_3: Color = Color.RED
_enum_member_4: ProtocolRed = cast(Color, None)
_enum_member_5: ProtocolRed = cast(Shape, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (m.GetAttr(m.Type(runtime.get_name(Color)), "RED"), Literal[Color.RED], True),
        (m.GetAttr(m.Type(runtime.get_name(Color)), "RED"), Literal[Color.BLUE], False),
        (m.GetAttr(m.Type(runtime.get_name(Color)), "RED"), Color, True),
        (Color, ProtocolRed, True),
        (Shape, ProtocolRed, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_enum_members(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.object, Color)
    a_meta = a if isinstance(a, m.GetAttr) else runtime.convert_and_add(r, s, a)
    actual = subtype.issubtype(r, a_meta, runtime.convert_and_add(r, s, b))
    assert (actual is None) == expected, repr(actual)
