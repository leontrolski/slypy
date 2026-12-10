from slypy import metatypes as m
from slypy.check import subtype
from tests import helpers
import pytest

# Define some reusable class instances
A = m.ClassName("A")
B = m.ClassName("B")
Bool = m.ClassName("builtins->bool")
Int = m.ClassName("builtins->int")
Str = m.ClassName("builtins->str")


@pytest.mark.parametrize(
    "a, b, is_subtype",
    [
        (A, A, True),
        (A, B, False),
        (m.Literal.make(1), Int, True),
        (m.Literal.make(1), m.Union.make(m.Literal.make(1)), True),
        (m.Literal.make(1), m.Union.make(m.Literal.make(1), m.Literal.make(2)), True),
        (m.Union.make(m.Literal.make(1), m.Literal.make(2)), m.Union.make(m.Literal.make(1), m.Literal.make(2)), True),
        (
            m.Union.make(m.Literal.make(1), m.Literal.make(2)),
            m.Union.make(m.Literal.make(1), m.Literal.make(2), m.Literal.make(4)),
            True,
        ),
        (
            m.Union.make(m.Literal.make(1), m.Literal.make(2), m.Literal.make(4)),
            m.Union.make(m.Literal.make(1), m.Literal.make(2)),
            False,
        ),
        (m.Union.make(m.Literal.make(1), m.Literal.make(2)), m.Literal.make(1), False),
        (Int, m.Literal.make(1), False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype(a: m.MetaType, b: m.MetaType, is_subtype: bool) -> None:
    registry = m.Registry()
    registry.add(Int, m.Class(Int, (), (), ()))
    registry.add(Str, m.Class(Str, (), (), ()))
    registry.add(A, m.Class(A, (), (), ()))
    registry.add(B, m.Class(B, (), (), ()))
    actual = subtype.issubtype(registry, a, b)
    assert (actual is None) == is_subtype


P = m.ProtocolName("P")


SelfA = m.TypeVar("Self", 0, A, A, m.Variance.INVARIANT)


@pytest.mark.parametrize(
    "a, b, is_subtype",
    [
        (SelfA, A, True),
        (A, SelfA, False),
        (m.Type(SelfA), m.Type(A), True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_self_var(a: m.MetaType, b: m.MetaType, is_subtype: bool) -> None:
    registry = m.Registry()
    registry.add(A, m.Class(A, (), (), ()))
    actual = subtype.issubtype(registry, a, b)
    assert (actual is None) == is_subtype, repr(actual)
