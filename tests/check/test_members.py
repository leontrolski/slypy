"""A member of a class is compared as what is read from it and, when it can be set, as what it is set to.

A property is converted to a `m.Field` of its getter, a `m.Method` that reading the property calls (so its `self` is
that of any other method, see `test_explicit_self`). It is `readonly` without a setter. With one, `m.Field.t_set` is
what it is set to, which doesn't have to be what it returns. So against a settable member, a property is covariant in
what it returns and contravariant in what it is set to. For an attribute those are the one type, which is why it is
invariant (see `test_invariance`).

A method is compared as the value that is read, with `_issubtype` deciding whether that can be called (see
`test_callable_kinds`). So it is an `object` like any other, and can be implemented by anything that can be called.
"""

from __future__ import annotations
from typing import Any, ClassVar, Protocol, Self, cast

import pytest
from slypy import metatypes as m, runtime
from slypy.check import concrete, variance
from slypy.typeshed import builtins
from tests import helpers


class ProtocolX(Protocol):
    x: int


class ProtocolXSetter(Protocol):
    @property
    def x(self) -> int: ...
    @x.setter
    def x(self, value: int) -> None: ...


class ProtocolXWideSetter(Protocol):
    @property
    def x(self) -> int: ...
    @x.setter
    def x(self, value: int | str) -> None: ...


class ProtocolXSelf(Protocol):
    @property
    def x(self) -> Self: ...
    @x.setter
    def x(self, value: Self) -> None: ...


class ConcreteX:
    x: int


class ConcreteXBool:
    x: bool


class ConcreteXClassVar:
    x: ClassVar[int] = 1


class ConcreteXProperty:
    @property
    def x(self) -> int:
        return 1


class ConcreteXSetter:
    @property
    def x(self) -> int:
        return 1

    @x.setter
    def x(self, value: int) -> None: ...


class ConcreteXWideSetter:
    @property
    def x(self) -> int:
        return 1

    @x.setter
    def x(self, value: int | str) -> None: ...


class ConcreteXStrSetter:
    @property
    def x(self) -> int:
        return 1

    @x.setter
    def x(self, value: str) -> None: ...


class ConcreteXBoolGetter:
    @property
    def x(self) -> bool:
        return True

    @x.setter
    def x(self, value: int) -> None: ...


class ConcreteXSelf:
    @property
    def x(self) -> Self:
        return self

    @x.setter
    def x(self, value: Self) -> None: ...


class ConcreteXSelfSub(ConcreteXSelf): ...


class ConcreteXOwn:
    x: ConcreteXOwn


class ConcreteXOwnSub(ConcreteXOwn): ...


class GenericXSetter[T]:
    @property
    def x(self) -> T: ...  # type: ignore[empty-body]
    @x.setter
    def x(self, value: T) -> None: ...


class GenericXReturns[T]:
    @property
    def x(self) -> T: ...  # type: ignore[empty-body]
    @x.setter
    def x(self, value: int) -> None: ...


class GenericXSetTo[T]:
    @property
    def x(self) -> int:
        return 1

    @x.setter
    def x(self, value: T) -> None: ...


# result: b = cast(a, None)
# A property with a setter is settable, like an attribute
_setter_1: ProtocolX = cast(ConcreteXSetter, None)
_setter_2: ProtocolXSetter = cast(ConcreteXSetter, None)
_setter_3: ProtocolXSetter = cast(ConcreteX, None)
_setter_4: ProtocolXSetter = cast(ConcreteXProperty, None)  # type: ignore[assignment]
_setter_5: ProtocolXSetter = cast(ConcreteXClassVar, None)  # type: ignore[assignment]
_setter_6: ProtocolX = cast(ProtocolXSetter, None)
_setter_7: ProtocolXSetter = cast(ProtocolX, None)
# What it is set to doesn't have to be what it returns. It has to take whatever the protocol can be set to
_setter_8: ProtocolX = cast(ConcreteXWideSetter, None)
_setter_9: ProtocolXSetter = cast(ConcreteXWideSetter, None)
_setter_10: ProtocolXWideSetter = cast(ConcreteXWideSetter, None)
_setter_11: ProtocolXWideSetter = cast(ConcreteXSetter, None)  # type: ignore[assignment]
_setter_12: ProtocolXWideSetter = cast(ConcreteX, None)  # type: ignore[assignment]
_setter_13: ProtocolX = cast(ConcreteXStrSetter, None)  # type: ignore[assignment]
_setter_14: ProtocolX = cast(ProtocolXWideSetter, None)
_setter_15: ProtocolXWideSetter = cast(ProtocolX, None)  # type: ignore[assignment]
# And it only has to return a subtype of what the protocol does, which an attribute cannot
_setter_16: ProtocolX = cast(ConcreteXBoolGetter, None)
_setter_17: ProtocolX = cast(ConcreteXBool, None)  # type: ignore[assignment]
# `Self` is whatever implements the protocol, in the setter too
_setter_18: ProtocolXSelf = cast(ConcreteXSelf, None)
_setter_19: ProtocolXSelf = cast(ConcreteXSelfSub, None)
_setter_20: ProtocolXSelf = cast(ConcreteXOwn, None)
_setter_21: ProtocolXSelf = cast(ConcreteXOwnSub, None)  # type: ignore[assignment]
# A type var that is both returned and set is invariant
_setter_22: GenericXSetter[int | str] = cast(GenericXSetter[int], None)  # type: ignore[assignment]
_setter_23: GenericXSetter[int] = cast(GenericXSetter[int | str], None)  # type: ignore[assignment]
# Specialized
_setter_24: ProtocolXSetter = cast(GenericXSetter[int], None)
_setter_25: ProtocolXSetter = cast(GenericXSetter[str], None)  # type: ignore[assignment]
_setter_26: ProtocolX = cast(GenericXSetTo[int | str], None)
_setter_27: ProtocolX = cast(GenericXSetTo[str], None)  # type: ignore[assignment]
# A type var that is only returned, or only set, see DISAGREE_SETTER_VARIANCE below
_setter_28: GenericXReturns[int | str] = cast(GenericXReturns[int], None)  # type: ignore[assignment]
_setter_29: GenericXReturns[int] = cast(GenericXReturns[int | str], None)  # type: ignore[assignment]
_setter_30: GenericXSetTo[int] = cast(GenericXSetTo[int | str], None)  # type: ignore[assignment]
_setter_31: GenericXSetTo[int | str] = cast(GenericXSetTo[int], None)

DISAGREE_SETTER_VARIANCE = pytest.mark.xfail(
    reason="DISAGREE: mypy infers variance from only what a settable property returns (a TODO in its "
    "`infer_variance`), so `GenericXReturns` is invariant and `GenericXSetTo`, unsoundly, covariant. "
    "We also look at what it is set to, so they are covariant and contravariant"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ConcreteXSetter, ProtocolX, True),
        (ConcreteXSetter, ProtocolXSetter, True),
        (ConcreteX, ProtocolXSetter, True),
        (ConcreteXProperty, ProtocolXSetter, False),
        (ConcreteXClassVar, ProtocolXSetter, False),
        (ProtocolXSetter, ProtocolX, True),
        (ProtocolX, ProtocolXSetter, True),
        (ConcreteXWideSetter, ProtocolX, True),
        (ConcreteXWideSetter, ProtocolXSetter, True),
        (ConcreteXWideSetter, ProtocolXWideSetter, True),
        (ConcreteXSetter, ProtocolXWideSetter, False),
        (ConcreteX, ProtocolXWideSetter, False),
        (ConcreteXStrSetter, ProtocolX, False),
        (ProtocolXWideSetter, ProtocolX, True),
        (ProtocolX, ProtocolXWideSetter, False),
        (ConcreteXBoolGetter, ProtocolX, True),
        (ConcreteXBool, ProtocolX, False),
        (ConcreteXSelf, ProtocolXSelf, True),
        (ConcreteXSelfSub, ProtocolXSelf, True),
        (ConcreteXOwn, ProtocolXSelf, True),
        (ConcreteXOwnSub, ProtocolXSelf, False),
        (GenericXSetter[int], GenericXSetter[int | str], False),
        (GenericXSetter[int | str], GenericXSetter[int], False),
        (GenericXSetter[int], ProtocolXSetter, True),
        (GenericXSetter[str], ProtocolXSetter, False),
        (GenericXSetTo[int | str], ProtocolX, True),
        (GenericXSetTo[str], ProtocolX, False),
        pytest.param(GenericXReturns[int], GenericXReturns[int | str], False, marks=DISAGREE_SETTER_VARIANCE),
        (GenericXReturns[int | str], GenericXReturns[int], False),
        pytest.param(GenericXSetTo[int | str], GenericXSetTo[int], False, marks=DISAGREE_SETTER_VARIANCE),
        pytest.param(GenericXSetTo[int], GenericXSetTo[int | str], True, marks=DISAGREE_SETTER_VARIANCE),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_property_setter_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_property_setter_field() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.NoneType)
    int_, str_ = m.ClassName("builtins->int"), m.ClassName("builtins->str")

    def getter(name: m.ClassName) -> m.Method:
        return m.Method(kind="property", fn=m.FnName(f"{name.absolute_name}.x"))

    # Without a setter it is `readonly`, with one `t_set` is the type of the value
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, ConcreteXProperty))
    assert r.get(name).fields == (m.Field("x", getter(name), readonly=True),)
    assert concrete.concrete(r, name)["x"] == concrete.ConcreteField(int_, readonly=True)
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, ConcreteXSetter))
    assert r.get(name).fields == (m.Field("x", getter(name), t_set=int_),)
    assert concrete.concrete(r, name)["x"] == concrete.ConcreteField(int_, t_set=int_)
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, ConcreteXWideSetter))
    assert r.get(name).fields == (m.Field("x", getter(name), t_set=m.Union.make(int_, str_)),)

    # Which is specialized along with what it returns
    generic = runtime.assert_name_class(runtime.convert_and_add(r, s, GenericXSetter))
    [t] = r.get(generic).type_vars
    assert isinstance(t, m.TypeVar)
    assert r.get(generic).fields == (m.Field("x", getter(generic), t_set=t),)
    ts = concrete.concrete(r, m.Specialized(generic, m.Tuple.make((str_,))))
    assert ts["x"] == concrete.ConcreteField(str_, t_set=str_)

    # And `Self` in it is whatever it is read from
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, ConcreteXSelfSub))
    assert concrete.concrete(r, name)["x"] == concrete.ConcreteField(name, t_set=name)


@pytest.mark.parametrize(
    "t, expected",
    [
        (GenericXSetter, m.Variance.INVARIANT),
        (GenericXReturns, m.Variance.COVARIANT),
        (GenericXSetTo, m.Variance.CONTRAVARIANT),
    ],
    ids=helpers.id_repr,
)
def test_property_setter_variance(t: object, expected: m.Variance) -> None:
    r, s = helpers.registry(builtins.int, builtins.NoneType)
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, t))
    assert variance.infer_variances(r, name) == (expected,)


class ProtocolCall(Protocol):
    def __call__(self, x: int, /) -> str: ...


class ProtocolCallStr(Protocol):
    def __call__(self, x: str, /) -> str: ...


class ProtocolFMethod(Protocol):
    def f(self, x: int, /) -> str: ...


class ProtocolFMake(Protocol):
    def f(self) -> ConcreteFMethod: ...


class ProtocolFObject(Protocol):
    @property
    def f(self) -> object: ...


class ProtocolFInt(Protocol):
    @property
    def f(self) -> int: ...


class ProtocolFCall(Protocol):
    @property
    def f(self) -> ProtocolCall: ...


class ProtocolFCallStr(Protocol):
    @property
    def f(self) -> ProtocolCallStr: ...


class ProtocolFIntOrCall(Protocol):
    @property
    def f(self) -> int | ProtocolCall: ...


class ConcreteFMethod:
    def f(self, x: int) -> str: ...  # type: ignore[empty-body]


class ConcreteFAny:
    f: Any


class ConcreteFObject:
    f: object


class ConcreteFCall:
    f: ProtocolCall


class ConcreteFCallStr:
    f: ProtocolCallStr


class ConcreteFType:
    f: type[ConcreteFMethod]


# result: b = cast(a, None)
# A bound method is a value like any other, it is an `object` and conforms to a protocol with `__call__`
_member_1: ProtocolFObject = cast(ConcreteFMethod, None)
_member_2: ProtocolFCall = cast(ConcreteFMethod, None)
_member_3: ProtocolFIntOrCall = cast(ConcreteFMethod, None)
_member_4: ProtocolFInt = cast(ConcreteFMethod, None)  # type: ignore[assignment]
_member_5: ProtocolFCallStr = cast(ConcreteFMethod, None)  # type: ignore[assignment]
# A method can be implemented by anything that can be called, which is not only a `m.Callable`
_member_6: ProtocolFMethod = cast(ConcreteFAny, None)
_member_7: ProtocolFMethod = cast(ConcreteFCall, None)
_member_8: ProtocolFMake = cast(ConcreteFType, None)
_member_9: ProtocolFMethod = cast(ConcreteFCallStr, None)  # type: ignore[assignment]
_member_10: ProtocolFMethod = cast(ConcreteFObject, None)  # type: ignore[assignment]
_member_11: ProtocolFMethod = cast(ConcreteFType, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ConcreteFMethod, ProtocolFObject, True),
        (ConcreteFMethod, ProtocolFCall, True),
        (ConcreteFMethod, ProtocolFIntOrCall, True),
        (ConcreteFMethod, ProtocolFInt, False),
        (ConcreteFMethod, ProtocolFCallStr, False),
        (ConcreteFAny, ProtocolFMethod, True),
        (ConcreteFCall, ProtocolFMethod, True),
        (ConcreteFType, ProtocolFMake, True),
        (ConcreteFCallStr, ProtocolFMethod, False),
        (ConcreteFObject, ProtocolFMethod, False),
        (ConcreteFType, ProtocolFMethod, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_is_method_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
