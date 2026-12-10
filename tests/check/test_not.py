"""`m.Not` is everything that is not of a type. Python has no spelling for it, so `runtime` never converts to one.

`~A` is a subtype of `~B` when `B` is a subtype of `A`. Other than that, all that is known of `~A` is that it is an
`object`, which is also what is read from it (see `test_get_attr`).

`A` is a subtype of `~B` when nothing is both an `A` and a `B`, which is the same as `B` being a subtype of `~A`. That
is only known of a literal, as it is a single value: it is a subtype of `~B` when it is not a subtype of `B`, whether
that is a class, a protocol or a callable. `None`, a `bool` and an enum are the unions of their literals (see
`test_equivalences`). Any two classes could have a subclass of both, so one is never a subtype of `~` the other.

`Not.make` of a union is an intersection, see FUTURE_INTERSECTION below.
"""

from __future__ import annotations
import enum
from typing import Any, Callable, Literal, Protocol, cast

import pytest
from slypy import metatypes as m, runtime
from slypy.check import subtype, variance
from slypy.typeshed import builtins
from tests import helpers


class NotBase: ...


class NotSub(NotBase): ...


class NotOther: ...


class MyInt(int): ...


class Color(enum.Enum):
    RED = 1
    BLUE = 2


class Shape(enum.Enum):
    SQUARE = 1


class Number(enum.IntEnum):
    ONE = 1


class ProtocolEmpty(Protocol): ...


class ProtocolX(Protocol):
    x: int


class ProtocolAdd(Protocol):
    def __add__(self, other: int) -> int: ...


class ProtocolAddStr(Protocol):
    def __add__(self, other: str) -> str: ...


class ProtocolAddT[T](Protocol):
    def __add__(self, other: T) -> T: ...


def to_none() -> None: ...


type AliasStrOrNone = str | None
type AliasIntOrNone = int | None

R, S = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.list, builtins.object, builtins.NoneType)


def meta(t: object) -> m.MetaType:
    # Not `isinstance(t, m.MetaType)`, as it has `Specialized[...]`s in it
    return cast(m.MetaType, t) if isinstance(t, m.Base) else runtime.convert_and_add(R, S, t)


def not_(t: object) -> m.MetaType:
    return m.Not(meta(t))


def union(*ts: object) -> m.MetaType:
    return m.Union.make(*(meta(t) for t in ts))


def type_var(name: str, bound: object) -> m.TypeVar:
    return m.TypeVar(name, 0, m.FnName("tests->f"), meta(bound), m.Variance.INVARIANT)


def protocol_add(t: m.MetaType) -> m.MetaType:
    name = meta(ProtocolAddT)
    assert isinstance(name, m.ProtocolName)
    return m.Specialized(name, m.Tuple.make((t,)))


FUTURE_INTERSECTION = pytest.mark.xfail(
    raises=NotImplementedError,
    reason="FUTURE: `Intersection`, which is what `Not.make` of a union is",
)
FUTURE_TYPE_VAR_WITHIN = pytest.mark.xfail(
    reason="FUTURE: a literal that is not a subtype of a type with a type var in it could still be one for some type "
    "that the type var could be, so this is `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        # `~A` is a subtype of `~B` when `B` is a subtype of `A`
        (not_(NotBase), not_(NotSub), True),
        (not_(NotSub), not_(NotBase), False),
        (not_(NotBase), not_(NotBase), True),
        (not_(int), not_(Literal[1]), True),
        (not_(Literal[1]), not_(int), False),
        (not_(NotBase), not_(NotOther), False),
        # All that is known of it other than that is that it is an `object`
        (not_(NotBase), object, True),
        (not_(NotBase), NotBase, False),
        (not_(NotBase), NotOther, False),
        (not_(NotBase), ProtocolEmpty, True),
        (not_(NotBase), ProtocolX, False),
        (not_(NotBase), Literal[1], False),
        (not_(NotBase), union(NotOther, not_(NotBase)), True),
        (not_(NotBase), union(NotBase, not_(NotOther)), False),
        # A literal is not another literal
        (Literal[1], not_(Literal[2]), True),
        (Literal[1], not_(Literal[1]), False),
        (Literal[1, 2], not_(Literal[3]), True),
        (Literal[1, 2], not_(Literal[2]), False),
        (Literal[True], not_(Literal[1]), True),
        # Or of a class that its own class is not a subclass of
        (Literal[1], not_(str), True),
        (Literal[1], not_(int), False),
        (Literal[1], not_(object), False),
        (Literal[1], not_(bool), True),
        (Literal[True], not_(int), False),
        (Literal[1], not_(MyInt), True),
        (Literal[1], not_(float), False),
        (Literal[1], not_(list[int]), True),
        (Literal[1], not_(tuple[int, ...]), True),
        (Literal[1], not_(type[int]), True),
        # Which is the same the other way around
        (str, not_(Literal[1]), True),
        (int, not_(Literal[1]), False),
        (tuple[int, str], not_(Literal[1]), True),
        (type[int], not_(Literal[1]), True),
        # `None`, a `bool` and an enum are the unions of their literals
        (None, not_(int), True),
        (int, not_(None), True),
        (None, not_(None), False),
        (int | None, not_(None), False),
        (int | str, not_(None), True),
        (bool, not_(None), True),
        (bool, not_(str), True),
        (bool, not_(int), False),
        (bool, not_(Literal[True]), False),
        (Color, not_(Literal[Color.RED]), False),
        (Literal[Color.BLUE], not_(Literal[Color.RED]), True),
        (Color, not_(Shape), True),
        (Color, not_(Color), False),
        (Color, not_(int), True),
        (Number, not_(int), False),
        (tuple[int, None], not_(None), True),
        # Any two classes could have a subclass of both
        (NotBase, not_(NotOther), False),
        (NotSub, not_(NotBase), False),
        (NotBase, not_(NotBase), False),
        (tuple[int, str], not_(NotBase), False),
        # A literal is not of a protocol or a callable that its own class is not a subtype of
        (Literal[1], not_(ProtocolX), True),
        (Literal[1], not_(Callable[[], int]), True),
        (Literal[1], not_(ProtocolEmpty), False),
        (Literal[1], not_(ProtocolAdd), False),
        (Literal[1], not_(ProtocolAddStr), True),
        (bool, not_(ProtocolAddStr), True),
        (ProtocolAddStr, not_(Literal[1]), True),
        (ProtocolX, not_(None), True),
        (ProtocolEmpty, not_(None), False),
        (Callable[[], None], not_(None), True),
        (to_none, not_(None), True),
        (Literal[1], not_(protocol_add(meta(int))), False),
        (Literal[1], not_(protocol_add(meta(str))), True),
        (Literal[1], not_(protocol_add(type_var("T", str))), True),
        pytest.param(Literal[1], not_(protocol_add(type_var("T", int))), False, marks=FUTURE_TYPE_VAR_WITHIN),
        # What is negated is looked up
        (Literal[1], not_(AliasStrOrNone), True),
        (Literal[1], not_(AliasIntOrNone), False),
        (None, not_(AliasIntOrNone), False),
        (Literal[1], not_(str | None), True),
        (Literal[1], not_(int | None), False),
        (Literal[1], not_(not_(int)), True),
        (Literal[1], not_(not_(str)), False),
        (Literal[1], not_(type_var("T", str)), True),
        (Literal[1], not_(type_var("T", int)), False),
        (int, not_(AliasStrOrNone), False),
        (int, not_(type_var("T", None)), True),
        (int, not_(not_(int)), True),
        (int, not_(not_(None)), False),
        (NotBase, not_(type_var("T", NotOther)), False),
        (type_var("T", int), not_(None), True),
        (type_var("T", int | None), not_(None), False),
        (not_(type_var("T", int)), not_(type_var("T", int)), True),
        pytest.param(Literal[1], m.Not.make(meta(str | None)), True, marks=FUTURE_INTERSECTION),
        # `Any` is compatible with everything, and `Unknown` with nothing
        (Literal[1], not_(Any), True),
        (Any, not_(int), True),
        (not_(NotBase), Any, True),
        (Literal[1], not_(m.Unknown()), False),
        (m.Unknown(), not_(int), False),
        # In a union
        (Literal[1], union(str, not_(int)), False),
        (Literal[1], union(str, not_(None)), True),
        (None, union(str, not_(None)), False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_not(a: object, b: object, expected: bool) -> None:
    actual = subtype.issubtype(R, meta(a), meta(b))
    assert (actual is None) == expected, repr(actual)


def test_issubtype_not_variance() -> None:
    # A type var that is negated is contravariant
    box, object_ = m.ClassName("tests->Box"), m.ClassName("builtins->object")
    t = m.TypeVar("T", 0, box, object_, m.Variance.INFER_VARIANCE)
    r = m.Registry(dict(R._refs))
    r.add(box, m.Class(box, (t,), (object_,), (m.Field("x", m.Not(t), readonly=True),)))
    assert variance.infer_variances(r, box) == (m.Variance.CONTRAVARIANT,)

    box_base, box_sub = (
        m.Specialized(box, m.Tuple.make((meta(NotBase),))),
        m.Specialized(box, m.Tuple.make((meta(NotSub),))),
    )
    assert subtype.issubtype(r, box_base, box_sub) is None
    assert subtype.issubtype(r, box_sub, box_base) is not None
    assert subtype.issubtype(r, m.GetAttr(box_base, "x"), not_(NotSub)) is None
    assert subtype.issubtype(r, m.GetAttr(box_sub, "x"), not_(NotBase)) is not None
