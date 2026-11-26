import dataclasses
from typing import Generic, TypeVar, cast

import pytest
from slypy import check, metatypes as m, runtime
from slypy.check.subtype import get_attr
from slypy.typeshed import builtins
from tests import helpers

T = TypeVar("T")


class Inner[T: str]:
    x: T


class Outer[T: int]:
    inner: Inner[str]


@pytest.mark.parametrize("first", [Inner, Outer], ids=helpers.id_repr)
def test_referenced_class_keeps_its_own_type_vars(first: type[object]) -> None:
    r, s = helpers.registry()
    runtime.convert_and_add(r, s, first)
    runtime.convert_and_add(r, s, Outer)

    name = m.ClassName("tests.runtime.test_scope->Inner")
    type_var = m.TypeVar(
        name="T",
        index=0,
        at=name,
        bound=m.ClassName("builtins->str"),
        variance=m.Variance.INFER_VARIANCE,
    )
    assert r.get(name) == m.Class(
        name,
        (type_var,),
        (m.ClassName("builtins->object"),),
        (m.Field("x", type_var),),
    )


class Helper:
    def identity(self, x: T) -> T:
        return x


class Producer[T]:
    helper: Helper

    def get(self) -> T: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
_producer_1: Producer[int | str] = cast(Producer[int], None)
_producer_2: Producer[int] = cast(Producer[int | str], None)  # type: ignore[assignment]


@pytest.mark.parametrize("first", [Helper, Producer], ids=helpers.id_repr)
def test_referenced_method_keeps_its_own_type_vars(first: type[object]) -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    runtime.convert_and_add(r, s, first)
    a_meta = runtime.convert_and_add(r, s, Producer[int])
    b_meta = runtime.convert_and_add(r, s, Producer[int | str])

    # `Producer` is covariant, unless `Helper.identity`'s `T` gets mistaken for `Producer`'s
    assert check.issubtype(r, a_meta, b_meta) is None
    assert check.issubtype(r, b_meta, a_meta) is not None

    name = m.FnName("tests.runtime.test_scope->Helper.identity")
    assert r.get(name).returns == m.TypeVar(
        name="T",
        index=0,
        at=name,
        bound=m.Intersection.make(),
        variance=m.Variance.INVARIANT,
    )


class SameName(Generic[T, helpers.T]):
    first: T
    second: helpers.T


def same_name(x: T, y: helpers.T) -> None: ...


# mypy is happy with this, and keeps the two `T`s apart
def _same_name(pair: SameName[int, str]) -> tuple[int, str]:
    return pair.first, pair.second


def test_same_name_type_vars() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)

    name = runtime.assert_name_class(runtime.convert_and_add(r, s, SameName))
    type_var = m.TypeVar(
        name="T",
        index=0,
        at=name,
        bound=m.Intersection.make(),
        variance=m.Variance.INVARIANT,
    )
    type_var_other = dataclasses.replace(type_var, index=1)
    assert r.get(name) == m.Class(
        name,
        (type_var, type_var_other),
        (m.ClassName("builtins->object"),),
        (m.Field("first", type_var), m.Field("second", type_var_other)),
    )
    assert repr(r.get(name).type_vars) == f"(T@{name!r}, T'@{name!r})"
    assert m.walk(type_var_other, lambda t: t) == type_var_other

    specialized = runtime.convert_and_add(r, s, SameName[int, str])
    assert isinstance(specialized, m.ClassSpecialized)
    assert get_attr(r, m.GetAttr(specialized, "first")) == m.ClassName("builtins->int")
    assert get_attr(r, m.GetAttr(specialized, "second")) == m.ClassName("builtins->str")


def test_same_name_type_vars_function() -> None:
    r, s = helpers.registry()
    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, same_name))
    type_var = m.TypeVar(
        name="T",
        index=0,
        at=name,
        bound=m.Intersection.make(),
        variance=m.Variance.INVARIANT,
    )
    parameters = r.get(name).parameters
    assert not isinstance(parameters, m.AnyParameters)
    x, y = parameters
    assert x.t == type_var
    assert y.t == dataclasses.replace(type_var, index=1)
