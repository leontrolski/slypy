from __future__ import annotations
from typing import Callable, Generic, Protocol, TypeVar, cast
from slypy import metatypes as m

import pytest
from slypy.typeshed import builtins
from tests import helpers


class A: ...


class Covariant[T]: ...


# result: b = cast(a, None)
_list_1: list[int | str] = cast(list[int | str], None)
_list_2: list[int | str] = cast(list[int], None)  # type: ignore[assignment]
_list_3: list[int] = cast(list[int | str], None)  # type: ignore[assignment]
_tuple_1: tuple[int | str, ...] = cast(tuple[int | str, ...], None)
_tuple_2: tuple[int | str, ...] = cast(tuple[int, ...], None)
_tuple_3: tuple[int, ...] = cast(tuple[int | str, ...], None)  # type: ignore[assignment]
_tuple_4: tuple[int | str] = cast(tuple[int | str], None)
_tuple_5: tuple[int | str] = cast(tuple[int], None)
_tuple_6: tuple[int] = cast(tuple[int | str], None)  # type: ignore[assignment]
_tuple_7: tuple[int, str] = cast(tuple[int, str], None)
_tuple_8: tuple[int] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_9: tuple[int, str] = cast(tuple[int], None)  # type: ignore[assignment]
_tuple_10: tuple[int, int] = cast(tuple[int], None)  # type: ignore[assignment]
_covariant_1: Covariant[int | str] = cast(Covariant[int | str], None)
_covariant_2: Covariant[int | str] = cast(Covariant[int], None)
_covariant_3: Covariant[int] = cast(Covariant[int | str], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (int, int | str, True),
        (list[int | str], list[int | str], True),
        (list[int], list[int | str], False),
        (list[int | str], list[int], False),
        (tuple[int | str, ...], tuple[int | str, ...], True),
        (tuple[int, ...], tuple[int | str, ...], True),
        (tuple[int | str, ...], tuple[int, ...], False),
        (tuple[int | str], tuple[int | str], True),
        (tuple[int], tuple[int | str], True),
        (tuple[int | str], tuple[int], False),
        (tuple[int, str], tuple[int, str], True),
        (tuple[int, str], tuple[int], False),
        (tuple[int], tuple[int, str], False),
        (tuple[int], tuple[int, int], False),
        (Covariant[int | str], Covariant[int | str], True),
        (Covariant[int], Covariant[int | str], True),
        (Covariant[int | str], Covariant[int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_generics_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.list)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ListOfInt(A, list[int]): ...


class SetOfInt(A, set[int]): ...


# result: b = cast(a, None)
_list_of_int_1: list[int] = cast(ListOfInt, None)
_list_of_int_2: list[int | str] = cast(ListOfInt, None)  # type: ignore[assignment]
_set_of_int_1: set[int] = cast(SetOfInt, None)
_set_of_int_2: list[int] = cast(SetOfInt, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ListOfInt, list[int], True),
        (ListOfInt, list[int | str], False),
        (SetOfInt, set[int], True),
        (SetOfInt, list[int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_generics_subclass_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.list, builtins.set)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class GenericParent[T]:
    def get(self) -> T: ...  # type: ignore[empty-body]


class GenericPair[T, U]:
    def left(self) -> T: ...  # type: ignore[empty-body]

    def right(self) -> U: ...  # type: ignore[empty-body]


class GenericPassthrough[T](GenericParent[T]): ...


class GenericFixed[T](GenericParent[int]): ...


class GenericSwapped[T, U](GenericPair[U, T]): ...


class GenericPartial[T](GenericPair[str, T]): ...


class GenericGrandChild(GenericFixed[str]): ...


class GenericList[T](list[T]): ...


# result: b = cast(a, None)
_generic_base_1: GenericParent[int] = cast(GenericPassthrough[int], None)
_generic_base_2: GenericParent[int | str] = cast(GenericPassthrough[int], None)
_generic_base_3: GenericParent[int] = cast(GenericPassthrough[int | str], None)  # type: ignore[assignment]
# The child's type args are not the parent's, they have to be mapped through the bases
_generic_base_4: GenericParent[int] = cast(GenericFixed[str], None)
_generic_base_5: GenericParent[str] = cast(GenericFixed[str], None)  # type: ignore[assignment]
_generic_base_6: GenericPair[str, int] = cast(GenericSwapped[int, str], None)
_generic_base_7: GenericPair[int, str] = cast(GenericSwapped[int, str], None)  # type: ignore[assignment]
_generic_base_8: GenericPair[str, int] = cast(GenericPartial[int], None)
_generic_base_9: GenericPair[int, int] = cast(GenericPartial[int], None)  # type: ignore[assignment]
_generic_base_10: GenericParent[int] = cast(GenericGrandChild, None)
_generic_base_11: GenericParent[str] = cast(GenericGrandChild, None)  # type: ignore[assignment]
# The parent's variance applies, not the child's
_generic_base_12: list[int] = cast(GenericList[int], None)
_generic_base_13: list[int | str] = cast(GenericList[int], None)  # type: ignore[assignment]
# Nothing to compare the type args against
_generic_base_14: object = cast(GenericFixed[str], None)
_generic_base_15: object = cast(list[int], None)
_generic_base_16: A = cast(GenericFixed[str], None)  # type: ignore[assignment]
# Unrelated classes
_generic_base_17: list[int] = cast(object, None)  # type: ignore[assignment]
_generic_base_18: list[int] = cast(A, None)  # type: ignore[assignment]
_generic_base_19: GenericParent[int] = cast(A, None)  # type: ignore[assignment]
_generic_base_20: GenericFixed[int] = cast(GenericParent[int], None)  # type: ignore[assignment]
# A bare generic is implicitly `X[Any]`, which `strict` only allows with `type-arg` ignored
_generic_base_21: GenericParent = cast(GenericFixed[str], None)  # type: ignore[type-arg]
_generic_base_22: GenericParent = cast(GenericGrandChild, None)  # type: ignore[type-arg]
_generic_base_23: list = cast(list[int], None)  # type: ignore[type-arg]
_generic_base_24: list[int] = cast(list, None)  # type: ignore[type-arg]
_generic_base_25: GenericFixed = cast(GenericParent, None)  # type: ignore[type-arg, assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (GenericPassthrough[int], GenericParent[int], True),
        (GenericPassthrough[int], GenericParent[int | str], True),
        (GenericPassthrough[int | str], GenericParent[int], False),
        (GenericFixed[str], GenericParent[int], True),
        (GenericFixed[str], GenericParent[str], False),
        (GenericSwapped[int, str], GenericPair[str, int], True),
        (GenericSwapped[int, str], GenericPair[int, str], False),
        (GenericPartial[int], GenericPair[str, int], True),
        (GenericPartial[int], GenericPair[int, int], False),
        (GenericGrandChild, GenericParent[int], True),
        (GenericGrandChild, GenericParent[str], False),
        (GenericList[int], list[int], True),
        (GenericList[int], list[int | str], False),
        (GenericFixed[str], object, True),
        (list[int], object, True),
        (GenericFixed[str], A, False),
        (object, list[int], False),
        (A, list[int], False),
        (A, GenericParent[int], False),
        (GenericParent[int], GenericFixed[int], False),
        # A bare generic is implicitly `X[Any]`
        (GenericFixed[str], GenericParent, True),
        (GenericGrandChild, GenericParent, True),
        (list[int], list, True),
        (list, list[int], True),
        (GenericParent, GenericFixed, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_generics_bases_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class InvariantParent[T]:
    t: T


class ContravariantParent[T]:
    def send(self, t: T) -> None: ...


class ContravariantProtocol[T](Protocol):
    def send(self, t: T) -> None: ...


class InvariantChild[T](InvariantParent[T]): ...


class ContravariantChild[T](ContravariantParent[T]): ...


class ContravariantGrandChild[T](ContravariantChild[T]): ...


class InvariantNested[T](GenericParent[list[T]]): ...


class CovariantNested[T](ContravariantParent[Callable[[T], int]]): ...


class InvariantMixed[T](ContravariantParent[T]):
    def get(self) -> T: ...  # type: ignore[empty-body]


class ContravariantOverride[T](ContravariantParent[T]):
    def send(self, t: object) -> None: ...


class ContravariantImplementation[T](ContravariantProtocol[T]): ...


class ContravariantChildProtocol[T](ContravariantProtocol[T], Protocol): ...


class ContravariantHasProtocol[T]:
    def sink(self) -> ContravariantChildProtocol[T]: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
# A type var that is only used in the bases gets its variance from them
_variance_base_1: InvariantChild[int] = cast(InvariantChild[int], None)
_variance_base_2: InvariantChild[int | str] = cast(InvariantChild[int], None)  # type: ignore[assignment]
_variance_base_3: InvariantChild[int] = cast(InvariantChild[int | str], None)  # type: ignore[assignment]
_variance_base_4: ContravariantChild[int] = cast(ContravariantChild[int | str], None)
_variance_base_5: ContravariantChild[int | str] = cast(ContravariantChild[int], None)  # type: ignore[assignment]
_variance_base_6: ContravariantGrandChild[int] = cast(ContravariantGrandChild[int | str], None)
_variance_base_7: ContravariantGrandChild[int | str] = cast(ContravariantGrandChild[int], None)  # type: ignore[assignment]
# The base's variance is multiplied by the variance of where the type var is in the base's type args
_variance_base_8: InvariantNested[int | str] = cast(InvariantNested[int], None)  # type: ignore[assignment]
_variance_base_9: InvariantNested[int] = cast(InvariantNested[int | str], None)  # type: ignore[assignment]
_variance_base_10: CovariantNested[int | str] = cast(CovariantNested[int], None)
_variance_base_11: CovariantNested[int] = cast(CovariantNested[int | str], None)  # type: ignore[assignment]
# The class's own fields and its bases both count
_variance_base_12: InvariantMixed[int | str] = cast(InvariantMixed[int], None)  # type: ignore[assignment]
_variance_base_13: InvariantMixed[int] = cast(InvariantMixed[int | str], None)  # type: ignore[assignment]
# It's the base that counts, not the inherited fields, an override no longer mentioning `T` changes nothing
_variance_base_14: ContravariantOverride[int] = cast(ContravariantOverride[int | str], None)
_variance_base_15: ContravariantOverride[int | str] = cast(ContravariantOverride[int], None)  # type: ignore[assignment]
# Protocols as bases, and the bases of protocols
_variance_base_16: ContravariantImplementation[int] = cast(ContravariantImplementation[int | str], None)
_variance_base_17: ContravariantImplementation[int | str] = cast(ContravariantImplementation[int], None)  # type: ignore[assignment]
_variance_base_18: ContravariantHasProtocol[int] = cast(ContravariantHasProtocol[int | str], None)
_variance_base_19: ContravariantHasProtocol[int | str] = cast(ContravariantHasProtocol[int], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (InvariantChild[int], InvariantChild[int], True),
        (InvariantChild[int], InvariantChild[int | str], False),
        (InvariantChild[int | str], InvariantChild[int], False),
        (ContravariantChild[int | str], ContravariantChild[int], True),
        (ContravariantChild[int], ContravariantChild[int | str], False),
        (ContravariantGrandChild[int | str], ContravariantGrandChild[int], True),
        (ContravariantGrandChild[int], ContravariantGrandChild[int | str], False),
        (InvariantNested[int], InvariantNested[int | str], False),
        (InvariantNested[int | str], InvariantNested[int], False),
        (CovariantNested[int], CovariantNested[int | str], True),
        (CovariantNested[int | str], CovariantNested[int], False),
        (InvariantMixed[int], InvariantMixed[int | str], False),
        (InvariantMixed[int | str], InvariantMixed[int], False),
        (ContravariantOverride[int | str], ContravariantOverride[int], True),
        (ContravariantOverride[int], ContravariantOverride[int | str], False),
        (ContravariantImplementation[int | str], ContravariantImplementation[int], True),
        (ContravariantImplementation[int], ContravariantImplementation[int | str], False),
        (ContravariantHasProtocol[int | str], ContravariantHasProtocol[int], True),
        (ContravariantHasProtocol[int], ContravariantHasProtocol[int | str], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_generics_bases_variance_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


TInvariant = TypeVar("TInvariant")
TCovariant = TypeVar("TCovariant", covariant=True)
TContravariant = TypeVar("TContravariant", contravariant=True)


class DeclaredInvariant(Generic[TInvariant]):
    def get(self) -> TInvariant: ...  # type: ignore[empty-body]


class DeclaredCovariant(Generic[TCovariant]): ...


class DeclaredContravariant(Generic[TContravariant]): ...


class InferredFromDeclared[T]:
    def get(self) -> DeclaredInvariant[T]: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
# A `TypeVar` has the variance that it is declared with, however it is used. Only that of a `class X[T]` is inferred
_variance_declared_1: DeclaredInvariant[int | str] = cast(DeclaredInvariant[int], None)  # type: ignore[assignment]
_variance_declared_2: DeclaredInvariant[int] = cast(DeclaredInvariant[int | str], None)  # type: ignore[assignment]
_variance_declared_3: DeclaredCovariant[int | str] = cast(DeclaredCovariant[int], None)
_variance_declared_4: DeclaredCovariant[int] = cast(DeclaredCovariant[int | str], None)  # type: ignore[assignment]
_variance_declared_5: DeclaredContravariant[int] = cast(DeclaredContravariant[int | str], None)
_variance_declared_6: DeclaredContravariant[int | str] = cast(DeclaredContravariant[int], None)  # type: ignore[assignment]
# Which is what one that is inferred is inferred from
_variance_declared_7: InferredFromDeclared[int | str] = cast(InferredFromDeclared[int], None)  # type: ignore[assignment]
_variance_declared_8: InferredFromDeclared[int] = cast(InferredFromDeclared[int | str], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (DeclaredInvariant[int], DeclaredInvariant[int | str], False),
        (DeclaredInvariant[int | str], DeclaredInvariant[int], False),
        (DeclaredCovariant[int], DeclaredCovariant[int | str], True),
        (DeclaredCovariant[int | str], DeclaredCovariant[int], False),
        (DeclaredContravariant[int | str], DeclaredContravariant[int], True),
        (DeclaredContravariant[int], DeclaredContravariant[int | str], False),
        (InferredFromDeclared[int], InferredFromDeclared[int | str], False),
        (InferredFromDeclared[int | str], InferredFromDeclared[int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_generics_declared_variance_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
