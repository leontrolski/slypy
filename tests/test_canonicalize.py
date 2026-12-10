from slypy import metatypes as m
from slypy import canonicalize

import pytest
from tests import helpers

# Define some reusable class instances
A = m.ClassName("A")
B = m.ClassName("B")
C = m.ClassName("C")
D = m.ClassName("D")
Bool = m.ClassName("builtins->bool")
Object = m.ClassName("builtins->object")

# An alias can be of anything, which is what is in a `m.Type` once it is looked up
AliasA = m.TypeAlias("AliasA")
AliasAB = m.TypeAlias("AliasAB")
AliasAny = m.TypeAlias("AliasAny")
AliasObject = m.TypeAlias("AliasObject")
AliasAndAB = m.TypeAlias("AliasAndAB")
AliasNotA = m.TypeAlias("AliasNotA")
AliasNotAB = m.TypeAlias("AliasNotAB")
AliasLiteral = m.TypeAlias("AliasLiteral")
AliasType = m.TypeAlias("AliasType")
REGISTRY = m.Registry(
    {
        AliasA: A,
        AliasAB: m.Union.make(AliasA, B),
        AliasAny: m.Any(),
        AliasObject: m.Intersection.make(),
        AliasAndAB: m.Intersection.make(A, B),
        AliasNotA: m.Not(A),
        AliasNotAB: m.Not(AliasAB),
        AliasLiteral: m.Literal.make(1),
        AliasType: m.Type(A),
    }
)


AB_TYPE = m.Union.make(m.Type(A), m.Type(B))
Ts = m.TypeVarTuple(name="Ts", index=0, at=A)


@pytest.mark.parametrize(
    "input_type, expected",
    [
        pytest.param(
            A,
            A,
            id="base_class",
        ),
        pytest.param(
            m.Union.make(A, m.Union.make(B)),
            m.Union.make(A, B),
            id="union_flatten",
        ),
        pytest.param(
            m.Intersection.make(A, m.Intersection.make(B)),
            m.Intersection.make(A, B),
            id="intersection_flatten",
        ),
        pytest.param(
            m.Intersection.make(A, m.Union.make(B, C)),
            m.Union.make(m.Intersection.make(A, B), m.Intersection.make(A, C)),
            id="intersection_distribute_union",
        ),
        pytest.param(
            m.Not(m.Not(A)),
            A,
            id="double_negation",
        ),
        pytest.param(
            m.Not(m.Union.make(A, B)),
            m.Intersection.make(m.Not(A), m.Not(B)),
            id="neg_union_to_intersection",
        ),
        pytest.param(
            m.Not(m.Intersection.make(A, B)),
            m.Union.make(m.Not(A), m.Not(B)),
            id="neg_intersection_to_union",
        ),
        pytest.param(
            m.Not(m.Intersection.make()),
            m.Union.make(),
            id="neg_any",
        ),
        pytest.param(
            m.Not(m.Union.make()),
            m.ClassName("builtins->object"),
            id="neg_never",
        ),
        pytest.param(
            m.Not(m.Any()),
            m.Any(),
            id="neg_gradual",
        ),
        pytest.param(
            m.Not(m.Unknown()),
            m.Unknown(),
            id="neg_unknown",
        ),
        pytest.param(
            m.Union.make(A, m.Union.make()),
            A,
            id="union_with_never",
        ),
        pytest.param(
            m.Intersection.make(A, m.Intersection.make()),
            A,
            id="intersection_with_any",
        ),
        pytest.param(
            m.Intersection.make(),
            m.ClassName("builtins->object"),
            id="empty_intersection",
        ),
        pytest.param(
            m.Union.make(),
            m.Union.make(),
            id="empty_union",
        ),
        pytest.param(
            m.Intersection.make(m.Intersection.make(A, m.Union.make(B, C)), D),
            m.Union.make(m.Intersection.make(A, B, D), m.Intersection.make(A, C, D)),
            id="deep_distributivity",
        ),
        pytest.param(
            m.Union.make(m.Union.make(A, B), m.Union.make(C, D)),
            m.Union.make(A, B, C, D),
            id="nested_unions_flatten",
        ),
        pytest.param(
            m.Intersection.make(m.Intersection.make(A, B), m.Intersection.make(C, D)),
            m.Intersection.make(A, B, C, D),
            id="nested_intersections_flatten",
        ),
        pytest.param(
            m.Not(m.Intersection.make(A, m.Union.make(B, C))),
            m.Union.make(
                m.Not(A),
                m.Intersection.make(m.Not(B), m.Not(C)),
            ),
            id="complex_negation",
        ),
        pytest.param(
            m.Type(A),
            m.Type(A),
            id="type",
        ),
        pytest.param(
            AliasAB,
            AliasAB,
            id="alias_not_looked_up",
        ),
        pytest.param(
            m.Type(AliasA),
            m.Type(A),
            id="type_alias",
        ),
        pytest.param(
            m.Type(AliasAB),
            m.Union.make(m.Type(A), m.Type(B)),
            id="type_alias_union",
        ),
        pytest.param(
            m.Union.make(m.Type(AliasAB), m.Type(C)),
            m.Union.make(m.Type(A), m.Type(B), m.Type(C)),
            id="type_alias_union_flatten",
        ),
        pytest.param(
            m.Tuple.make((m.Type(AliasAB),)),
            m.Tuple.make((m.Union.make(m.Type(A), m.Type(B)),)),
            id="type_alias_in_tuple",
        ),
        pytest.param(
            m.Tuple.make((m.Type(AliasAB),), m.Type(AliasAB), (m.Type(AliasA),)),
            m.Tuple.make((AB_TYPE,), AB_TYPE, (m.Type(A),)),
            id="type_alias_in_tuple_unpack",
        ),
        pytest.param(
            m.Tuple.make((m.Type(AliasA),), Ts),
            m.Tuple.make((m.Type(A),), Ts),
            id="type_alias_in_tuple_type_var_tuple",
        ),
        pytest.param(
            m.Type(AliasAny),
            m.TypeAny(),
            id="type_alias_any",
        ),
        pytest.param(
            m.Type(AliasObject),
            m.Type(Object),
            id="type_alias_empty_intersection",
        ),
        pytest.param(
            m.Type(AliasAndAB),
            m.Intersection.make(m.Type(A), m.Type(B)),
            id="type_alias_intersection",
        ),
        pytest.param(
            m.Type(AliasNotA),
            m.Intersection.make(m.Type(Object), m.Not(m.Type(A))),
            id="type_alias_negation",
        ),
        pytest.param(
            m.Type(AliasNotAB),
            m.Intersection.make(m.Type(Object), m.Not(m.Type(A)), m.Not(m.Type(B))),
            id="type_alias_neg_union",
        ),
        pytest.param(
            m.Type(m.TypeAlias("AliasMissing")),
            m.Error("Missing name: AliasMissing"),
            id="type_alias_missing",
        ),
    ],
    ids=helpers.id_repr,
)
def test_canonicalize(input_type: m.MetaType, expected: m.MetaType) -> None:
    actual = canonicalize.canonicalize(REGISTRY, input_type)
    assert actual == expected


@pytest.mark.parametrize("alias", [AliasLiteral, AliasType], ids=helpers.id_repr)
def test_canonicalize_type_invalid(alias: m.TypeAlias) -> None:
    assert isinstance(canonicalize.canonicalize(REGISTRY, m.Type(alias)), m.Error)
