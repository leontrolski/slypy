from __future__ import annotations
from typing import Callable, ClassVar, Literal, Protocol, Self, cast
from slypy import metatypes as m, runtime
from slypy.check import subtype

import pytest
from slypy.typeshed import builtins
from slypy.typeshed.typing import Iterable, Iterator
from tests import helpers


class ProtocolStr(Protocol):
    def foo(self, t: int) -> str: ...


class ProtocolStrInt(Protocol):
    def foo(self, t: int) -> str | int: ...


class ProtocolT[T, U](Protocol):
    def foo(self, t: T) -> U: ...


class ProtocolWideParam(Protocol):
    def foo(self, t: int | str) -> str: ...


class Concrete:
    def foo(self, t: int) -> str: ...  # type: ignore[empty-body]


class ConcreteWideParam:
    def foo(self, t: int | str) -> str: ...  # type: ignore[empty-body]


class ConcreteWideRet:
    def foo(self, t: int) -> str | int: ...  # type: ignore[empty-body]


class OneVar[T]:
    def foo(self, t: T) -> str: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
_protocol_generic_1: ProtocolT[int, str] = cast(Concrete, None)
_protocol_generic_2: ProtocolT[str, str] = cast(Concrete, None)  # type: ignore[assignment]
_protocol_generic_3: ProtocolStr = cast(Concrete, None)
_protocol_generic_4: ProtocolStrInt = cast(Concrete, None)
_protocol_generic_5: ProtocolStr = cast(ConcreteWideParam, None)
_protocol_generic_6: ProtocolWideParam = cast(Concrete, None)  # type: ignore[assignment]
_protocol_generic_7: ProtocolStr = cast(ConcreteWideRet, None)  # type: ignore[assignment]
_protocol_generic_8: ProtocolWideParam = cast(ConcreteWideParam, None)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Concrete, ProtocolT[int, str], True),
        (Concrete, ProtocolT[str, str], False),
        (Concrete, ProtocolStr, True),
        (Concrete, ProtocolStrInt, True),
        (ConcreteWideParam, ProtocolStr, True),
        (Concrete, ProtocolWideParam, False),
        (ConcreteWideRet, ProtocolStr, False),
        (ConcreteWideParam, ProtocolWideParam, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_protocol_generic(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.list)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class TypeBase: ...


class TypeSub(TypeBase): ...


class ProtocolCVInt(Protocol):
    x: ClassVar[int]


class ProtocolCVIntOrStr(Protocol):
    x: ClassVar[int | str]


class ProtocolCVBase(Protocol):
    x: ClassVar[TypeBase]


class ProtocolCVSub(Protocol):
    x: ClassVar[TypeSub]


class ProtocolIVInt(Protocol):
    x: int


class ProtocolPropertyInt(Protocol):
    @property
    def x(self) -> int: ...


class ConcreteCVInt:
    x: ClassVar[int] = 1


class ConcreteCVStr:
    x: ClassVar[str] = "text"


class ConcreteCVIntOrStr:
    x: ClassVar[int | str] = 1


class ConcreteCVBase:
    x: ClassVar[TypeBase]


class ConcreteCVSub:
    x: ClassVar[TypeSub]


class ConcreteIVInt:
    x: int

    def __init__(self, x: int) -> None:
        self.x = x


class ConcreteIVStr:
    x: str

    def __init__(self, x: str) -> None:
        self.x = x


class ConcretePropertyInt:
    @property
    def x(self) -> int: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
_cv_1: ProtocolCVInt = cast(ConcreteCVInt, None)
_cv_2: ProtocolCVInt = cast(ConcreteIVInt, None)  # type: ignore[assignment]
_cv_3: ProtocolCVInt = cast(ConcreteCVStr, None)  # type: ignore[assignment]
_cv_4: ProtocolCVIntOrStr = cast(ConcreteCVInt, None)  # type: ignore[assignment]
_cv_5: ProtocolCVInt = cast(ConcreteCVIntOrStr, None)  # type: ignore[assignment]
_cv_6: ProtocolCVBase = cast(ConcreteCVSub, None)  # type: ignore[assignment]
_cv_7: ProtocolCVSub = cast(ConcreteCVBase, None)  # type: ignore[assignment]
_cv_8: ProtocolIVInt = cast(ConcreteIVInt, None)
_cv_9: ProtocolIVInt = cast(ConcreteIVStr, None)  # type: ignore[assignment]
# A `ClassVar` can be read from an instance, but only set on the class
_cv_10: ProtocolPropertyInt = cast(ConcreteCVInt, None)
_cv_11: ProtocolIVInt = cast(ConcreteCVInt, None)  # type: ignore[assignment]
# A property is not on the class
_cv_12: ProtocolCVInt = cast(ConcretePropertyInt, None)  # type: ignore[assignment]
_cv_13: ProtocolPropertyInt = cast(ConcretePropertyInt, None)
_cv_14: ProtocolPropertyInt = cast(ConcreteIVInt, None)
_cv_15: ProtocolIVInt = cast(ConcretePropertyInt, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ConcreteCVInt, ProtocolCVInt, True),
        (ConcreteIVInt, ProtocolCVInt, False),
        (ConcreteCVStr, ProtocolCVInt, False),
        (ConcreteCVInt, ProtocolCVIntOrStr, False),
        (ConcreteCVIntOrStr, ProtocolCVInt, False),
        (ConcreteCVSub, ProtocolCVBase, False),
        (ConcreteCVBase, ProtocolCVSub, False),
        (ConcreteIVInt, ProtocolIVInt, True),
        (ConcreteIVStr, ProtocolIVInt, False),
        (ConcreteCVInt, ProtocolPropertyInt, True),
        (ConcreteCVInt, ProtocolIVInt, False),
        (ConcretePropertyInt, ProtocolCVInt, False),
        (ConcretePropertyInt, ProtocolPropertyInt, True),
        (ConcreteIVInt, ProtocolPropertyInt, True),
        (ConcretePropertyInt, ProtocolIVInt, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_classvars_protocol_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.NoneType, builtins.int, builtins.str)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ProtocolFAttr(Protocol):
    f: Callable[[int], str]


class ProtocolFAttrT[T, U](Protocol):
    f: Callable[[T], U]


class ProtocolFClassVar(Protocol):
    f: ClassVar[Callable[[int], str]]


class ProtocolFProperty(Protocol):
    @property
    def f(self) -> Callable[[int], str]: ...


class ProtocolFMethod(Protocol):
    def f(self, x: int, /) -> str: ...


class ProtocolFMethodNamed(Protocol):
    def f(self, x: int) -> str: ...


class ProtocolFStatic(Protocol):
    @staticmethod
    def f(x: int, /) -> str: ...


class ProtocolFClassMethod(Protocol):
    @classmethod
    def f(cls, x: int, /) -> str: ...


class ConcreteFAttr:
    f: Callable[[int], str]


class ConcreteFAttrWideParam:
    f: Callable[[int | str], str]


class ConcreteFAttrWideRet:
    f: Callable[[int], str | int]


class ConcreteFAttrTwoParams:
    f: Callable[[int, int], str]


class ConcreteFAttrInt:
    f: int


class ConcreteFClassVar:
    f: ClassVar[Callable[[int], str]]


class ConcreteFProperty:
    @property
    def f(self) -> Callable[[int], str]: ...  # type: ignore[empty-body]


class ConcreteFMethod:
    def f(self, x: int) -> str: ...  # type: ignore[empty-body]


class ConcreteFMethodWideParam:
    def f(self, x: int | str) -> str: ...  # type: ignore[empty-body]


class ConcreteFMethodWideRet:
    def f(self, x: int) -> str | int: ...  # type: ignore[empty-body]


class ConcreteFStatic:
    @staticmethod
    def f(x: int) -> str: ...  # type: ignore[empty-body]


class ConcreteFClassMethod:
    @classmethod
    def f(cls, x: int) -> str: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
# `f: Callable` is settable, so it is invariant and cannot be implemented by a method or property
_protocol_f_1: ProtocolFAttr = cast(ConcreteFAttr, None)
_protocol_f_2: ProtocolFAttr = cast(ConcreteFAttrWideParam, None)  # type: ignore[assignment]
_protocol_f_3: ProtocolFAttr = cast(ConcreteFAttrWideRet, None)  # type: ignore[assignment]
_protocol_f_4: ProtocolFAttr = cast(ConcreteFAttrInt, None)  # type: ignore[assignment]
_protocol_f_5: ProtocolFAttr = cast(ConcreteFProperty, None)  # type: ignore[assignment]
_protocol_f_6: ProtocolFAttr = cast(ConcreteFMethod, None)  # type: ignore[assignment]
_protocol_f_7: ProtocolFAttr = cast(ConcreteFStatic, None)  # type: ignore[assignment]
_protocol_f_8: ProtocolFAttr = cast(ConcreteFClassMethod, None)  # type: ignore[assignment]
_protocol_f_9: ProtocolFAttrT[int, str] = cast(ConcreteFAttr, None)
_protocol_f_10: ProtocolFAttrT[str, str] = cast(ConcreteFAttr, None)  # type: ignore[assignment]
_protocol_f_11: ProtocolFAttrT[int, str] = cast(ConcreteFMethod, None)  # type: ignore[assignment]
_protocol_f_12: ProtocolFClassVar = cast(ConcreteFClassVar, None)
_protocol_f_13: ProtocolFClassVar = cast(ConcreteFAttr, None)  # type: ignore[assignment]
_protocol_f_14: ProtocolFClassVar = cast(ConcreteFMethod, None)  # type: ignore[assignment]
_protocol_f_15: ProtocolFAttr = cast(ConcreteFClassVar, None)  # type: ignore[assignment]
# A read-only `f` is covariant and can be implemented by anything callable
_protocol_f_16: ProtocolFProperty = cast(ConcreteFAttr, None)
_protocol_f_17: ProtocolFProperty = cast(ConcreteFAttrWideParam, None)
_protocol_f_18: ProtocolFProperty = cast(ConcreteFAttrWideRet, None)  # type: ignore[assignment]
_protocol_f_19: ProtocolFProperty = cast(ConcreteFProperty, None)
_protocol_f_20: ProtocolFProperty = cast(ConcreteFMethod, None)
_protocol_f_21: ProtocolFProperty = cast(ConcreteFMethodWideParam, None)
_protocol_f_22: ProtocolFProperty = cast(ConcreteFMethodWideRet, None)  # type: ignore[assignment]
_protocol_f_23: ProtocolFProperty = cast(ConcreteFStatic, None)
_protocol_f_24: ProtocolFProperty = cast(ConcreteFClassMethod, None)
# A method can be implemented by a `Callable` attribute, which is not bound to `self`
_protocol_f_25: ProtocolFMethod = cast(ConcreteFAttr, None)
_protocol_f_26: ProtocolFMethod = cast(ConcreteFAttrWideParam, None)
_protocol_f_27: ProtocolFMethod = cast(ConcreteFAttrWideRet, None)  # type: ignore[assignment]
_protocol_f_28: ProtocolFMethod = cast(ConcreteFAttrTwoParams, None)  # type: ignore[assignment]
_protocol_f_29: ProtocolFMethod = cast(ConcreteFAttrInt, None)  # type: ignore[assignment]
_protocol_f_30: ProtocolFMethod = cast(ConcreteFProperty, None)
_protocol_f_31: ProtocolFMethod = cast(ConcreteFMethod, None)
_protocol_f_32: ProtocolFMethodNamed = cast(ConcreteFMethod, None)
_protocol_f_33: ProtocolFMethodNamed = cast(ConcreteFAttr, None)
# A classmethod or staticmethod can only be implemented by a classmethod or staticmethod
_protocol_f_34: ProtocolFStatic = cast(ConcreteFStatic, None)
_protocol_f_35: ProtocolFStatic = cast(ConcreteFClassMethod, None)
_protocol_f_36: ProtocolFStatic = cast(ConcreteFAttr, None)  # type: ignore[assignment]
_protocol_f_37: ProtocolFStatic = cast(ConcreteFMethod, None)  # type: ignore[assignment]
_protocol_f_38: ProtocolFClassMethod = cast(ConcreteFClassMethod, None)
_protocol_f_39: ProtocolFClassMethod = cast(ConcreteFAttr, None)  # type: ignore[assignment]
# Protocol to protocol
_protocol_f_40: ProtocolFMethod = cast(ProtocolFAttr, None)
_protocol_f_41: ProtocolFAttr = cast(ProtocolFMethod, None)  # type: ignore[assignment]
_protocol_f_42: ProtocolFProperty = cast(ProtocolFAttr, None)
_protocol_f_43: ProtocolFAttr = cast(ProtocolFProperty, None)  # type: ignore[assignment]
_protocol_f_44: ProtocolFProperty = cast(ProtocolFMethod, None)
_protocol_f_45: ProtocolFMethod = cast(ProtocolFProperty, None)
# A `ClassVar` has to be settable on the class, where there are no properties and methods cannot be set
_protocol_f_46: ProtocolFClassVar = cast(ConcreteFProperty, None)  # type: ignore[assignment]
_protocol_f_47: ProtocolFClassVar = cast(ConcreteFStatic, None)  # type: ignore[assignment]
_protocol_f_48: ProtocolFClassVar = cast(ConcreteFClassMethod, None)  # type: ignore[assignment]
# A classmethod or staticmethod has to be callable on the class, where there are no properties and methods take `self`
_protocol_f_49: ProtocolFStatic = cast(ConcreteFProperty, None)  # type: ignore[assignment]
_protocol_f_50: ProtocolFClassMethod = cast(ConcreteFProperty, None)  # type: ignore[assignment]
_protocol_f_51: ProtocolFClassMethod = cast(ConcreteFMethod, None)  # type: ignore[assignment]
_protocol_f_52: ProtocolFClassMethod = cast(ConcreteFStatic, None)
_protocol_f_53: ProtocolFMethod = cast(ConcreteFStatic, None)
_protocol_f_54: ProtocolFMethod = cast(ConcreteFClassMethod, None)
# mypy binds a callable `ClassVar` like a method when it is read from an instance, see the DISAGREE below
_protocol_f_55: ProtocolFProperty = cast(ConcreteFClassVar, None)  # type: ignore[assignment]
_protocol_f_56: ProtocolFMethod = cast(ConcreteFClassVar, None)  # type: ignore[assignment]
_protocol_f_57: ProtocolFStatic = cast(ConcreteFClassVar, None)  # type: ignore[assignment]
_protocol_f_58: ProtocolFClassMethod = cast(ConcreteFClassVar, None)  # type: ignore[assignment]

DISAGREE_PARAMETER_NAMES = pytest.mark.xfail(
    reason="DISAGREE: mypy ignores positional parameter names for protocol members other than `__call__`, "
    "we don't, as `ProtocolFMethodNamed.f(x=1)` cannot be called on `Callable[[int], str]`"
)
DISAGREE_CLASS_VAR_BOUND = pytest.mark.xfail(
    reason="DISAGREE: mypy binds a callable `ClassVar` like a method when it is read from an instance, so it sees "
    "`ConcreteFClassVar().f` as `Callable[[], str]`. We take the annotation at face value, so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ConcreteFAttr, ProtocolFAttr, True),
        (ConcreteFAttrWideParam, ProtocolFAttr, False),
        (ConcreteFAttrWideRet, ProtocolFAttr, False),
        (ConcreteFAttrInt, ProtocolFAttr, False),
        (ConcreteFProperty, ProtocolFAttr, False),
        (ConcreteFMethod, ProtocolFAttr, False),
        (ConcreteFStatic, ProtocolFAttr, False),
        (ConcreteFClassMethod, ProtocolFAttr, False),
        (ConcreteFAttr, ProtocolFAttrT[int, str], True),
        (ConcreteFAttr, ProtocolFAttrT[str, str], False),
        (ConcreteFMethod, ProtocolFAttrT[int, str], False),
        (ConcreteFClassVar, ProtocolFClassVar, True),
        (ConcreteFAttr, ProtocolFClassVar, False),
        (ConcreteFMethod, ProtocolFClassVar, False),
        (ConcreteFClassVar, ProtocolFAttr, False),
        (ConcreteFAttr, ProtocolFProperty, True),
        (ConcreteFAttrWideParam, ProtocolFProperty, True),
        (ConcreteFAttrWideRet, ProtocolFProperty, False),
        (ConcreteFProperty, ProtocolFProperty, True),
        (ConcreteFMethod, ProtocolFProperty, True),
        (ConcreteFMethodWideParam, ProtocolFProperty, True),
        (ConcreteFMethodWideRet, ProtocolFProperty, False),
        (ConcreteFStatic, ProtocolFProperty, True),
        (ConcreteFClassMethod, ProtocolFProperty, True),
        (ConcreteFAttr, ProtocolFMethod, True),
        (ConcreteFAttrWideParam, ProtocolFMethod, True),
        (ConcreteFAttrWideRet, ProtocolFMethod, False),
        (ConcreteFAttrTwoParams, ProtocolFMethod, False),
        (ConcreteFAttrInt, ProtocolFMethod, False),
        (ConcreteFProperty, ProtocolFMethod, True),
        (ConcreteFMethod, ProtocolFMethod, True),
        (ConcreteFMethod, ProtocolFMethodNamed, True),
        pytest.param(ConcreteFAttr, ProtocolFMethodNamed, True, marks=DISAGREE_PARAMETER_NAMES),
        (ConcreteFStatic, ProtocolFStatic, True),
        (ConcreteFClassMethod, ProtocolFStatic, True),
        (ConcreteFAttr, ProtocolFStatic, False),
        (ConcreteFMethod, ProtocolFStatic, False),
        (ConcreteFClassMethod, ProtocolFClassMethod, True),
        (ConcreteFAttr, ProtocolFClassMethod, False),
        (ProtocolFAttr, ProtocolFMethod, True),
        (ProtocolFMethod, ProtocolFAttr, False),
        (ProtocolFAttr, ProtocolFProperty, True),
        (ProtocolFProperty, ProtocolFAttr, False),
        (ProtocolFMethod, ProtocolFProperty, True),
        (ProtocolFProperty, ProtocolFMethod, True),
        (ConcreteFProperty, ProtocolFClassVar, False),
        (ConcreteFStatic, ProtocolFClassVar, False),
        (ConcreteFClassMethod, ProtocolFClassVar, False),
        (ConcreteFProperty, ProtocolFStatic, False),
        (ConcreteFProperty, ProtocolFClassMethod, False),
        (ConcreteFMethod, ProtocolFClassMethod, False),
        (ConcreteFStatic, ProtocolFClassMethod, True),
        (ConcreteFStatic, ProtocolFMethod, True),
        (ConcreteFClassMethod, ProtocolFMethod, True),
        pytest.param(ConcreteFClassVar, ProtocolFProperty, False, marks=DISAGREE_CLASS_VAR_BOUND),
        pytest.param(ConcreteFClassVar, ProtocolFMethod, False, marks=DISAGREE_CLASS_VAR_BOUND),
        pytest.param(ConcreteFClassVar, ProtocolFStatic, False, marks=DISAGREE_CLASS_VAR_BOUND),
        pytest.param(ConcreteFClassVar, ProtocolFClassMethod, False, marks=DISAGREE_CLASS_VAR_BOUND),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_protocol_callable_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ProtocolFUnbound(Protocol):
    def f(self, obj: ConcreteFMethod, x: int, /) -> str: ...


# result: b = cast(a, None)
# A class conforms to a protocol when what can be accessed on the class does, where methods are not bound to `self`
_class_protocol_1: ProtocolFMethod = cast(type[ConcreteFClassMethod], None)
_class_protocol_2: ProtocolFMethod = cast(type[ConcreteFStatic], None)
_class_protocol_3: ProtocolFMethod = cast(type[ConcreteFMethod], None)  # type: ignore[assignment]
_class_protocol_4: ProtocolFUnbound = cast(type[ConcreteFMethod], None)
_class_protocol_5: ProtocolFUnbound = cast(ConcreteFMethod, None)  # type: ignore[assignment]
# Instance attributes and properties are not on the class, only a `ClassVar` is
_class_protocol_6: ProtocolFMethod = cast(type[ConcreteFClassVar], None)
_class_protocol_7: ProtocolFMethod = cast(type[ConcreteFProperty], None)  # type: ignore[assignment]
_class_protocol_8: ProtocolFAttr = cast(type[ConcreteFClassVar], None)
_class_protocol_9: ProtocolFAttr = cast(type[ConcreteFAttr], None)  # type: ignore[assignment]
_class_protocol_10: ProtocolFAttr = cast(type[ConcreteFStatic], None)  # type: ignore[assignment]
_class_protocol_11: ProtocolFProperty = cast(type[ConcreteFClassVar], None)
_class_protocol_12: ProtocolFProperty = cast(type[ConcreteFAttr], None)  # type: ignore[assignment]
_class_protocol_13: ProtocolFProperty = cast(type[ConcreteFProperty], None)  # type: ignore[assignment]
_class_protocol_14: ProtocolIVInt = cast(type[ConcreteCVInt], None)
_class_protocol_15: ProtocolIVInt = cast(type[ConcreteCVStr], None)  # type: ignore[assignment]
_class_protocol_16: ProtocolIVInt = cast(type[ConcreteIVInt], None)  # type: ignore[assignment]
_class_protocol_17: ProtocolPropertyInt = cast(type[ConcreteCVInt], None)
# A protocol's `ClassVar` is on the class of the value, the class of a class is its metaclass
_class_protocol_18: ProtocolCVInt = cast(type[ConcreteCVInt], None)  # type: ignore[assignment]
_class_protocol_19: ProtocolFClassVar = cast(type[ConcreteFClassVar], None)  # type: ignore[assignment]
# An instance is never a class, even when it has everything that can be accessed on the class
_class_protocol_20: type[ProtocolFClassMethod] = cast(ConcreteFClassMethod, None)  # type: ignore[assignment]
_class_protocol_21: type[ProtocolFStatic] = cast(ConcreteFStatic, None)  # type: ignore[assignment]
_class_protocol_22: type[ProtocolFMethod] = cast(ConcreteFMethod, None)  # type: ignore[assignment]
_class_protocol_23: type[ProtocolCVInt] = cast(ConcreteCVInt, None)  # type: ignore[assignment]
# `type[a]` to `type[b]` is `a` to `b`
_class_protocol_24: type[ProtocolFClassMethod] = cast(type[ConcreteFClassMethod], None)
_class_protocol_25: type[ProtocolFClassMethod] = cast(type[ConcreteFMethod], None)  # type: ignore[assignment]
_class_protocol_26: type[ProtocolFMethod] = cast(type[ConcreteFAttr], None)
_class_protocol_27: type[ProtocolCVInt] = cast(type[ConcreteCVInt], None)
_class_protocol_28: type[ProtocolCVInt] = cast(type[ConcreteIVInt], None)  # type: ignore[assignment]
# See the DISAGREEs below
_class_protocol_29: ProtocolFStatic = cast(type[ConcreteFStatic], None)
_class_protocol_30: ProtocolFStatic = cast(type[ConcreteFClassMethod], None)
_class_protocol_31: ProtocolFClassMethod = cast(type[ConcreteFStatic], None)
_class_protocol_32: ProtocolFClassMethod = cast(type[ConcreteFClassMethod], None)
_class_protocol_33: ProtocolFMethod = cast(type[ConcreteFAttr], None)
_class_protocol_34: ProtocolFProperty = cast(type[ConcreteFStatic], None)  # type: ignore[assignment]
_class_protocol_35: ProtocolFProperty = cast(type[ConcreteFClassMethod], None)  # type: ignore[assignment]

DISAGREE_CLASS_METHOD = pytest.mark.xfail(
    reason="DISAGREE: mypy lets a class conform to a protocol with a classmethod or staticmethod, but not a `ClassVar`. "
    "We treat them the same, `type(ConcreteFStatic).f` is `type.f`, which does not exist, so these are `False`"
)
DISAGREE_INSTANCE_ATTRIBUTE = pytest.mark.xfail(
    reason="DISAGREE: mypy finds instance attributes on the class when the protocol member is a method, "
    "we don't, as `ConcreteFAttr.f` does not exist, so this is `False`"
)
DISAGREE_CLASS_PROPERTY = pytest.mark.xfail(
    reason="DISAGREE: mypy only lets a `ClassVar` on a class implement a protocol's property, "
    "we let anything that can be read from the class, so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[ConcreteFClassMethod], ProtocolFMethod, True),
        (type[ConcreteFStatic], ProtocolFMethod, True),
        (type[ConcreteFMethod], ProtocolFMethod, False),
        (type[ConcreteFMethod], ProtocolFUnbound, True),
        (ConcreteFMethod, ProtocolFUnbound, False),
        (type[ConcreteFClassVar], ProtocolFMethod, True),
        (type[ConcreteFProperty], ProtocolFMethod, False),
        (type[ConcreteFClassVar], ProtocolFAttr, True),
        (type[ConcreteFAttr], ProtocolFAttr, False),
        (type[ConcreteFStatic], ProtocolFAttr, False),
        (type[ConcreteFClassVar], ProtocolFProperty, True),
        (type[ConcreteFAttr], ProtocolFProperty, False),
        (type[ConcreteFProperty], ProtocolFProperty, False),
        (type[ConcreteCVInt], ProtocolIVInt, True),
        (type[ConcreteCVStr], ProtocolIVInt, False),
        (type[ConcreteIVInt], ProtocolIVInt, False),
        (type[ConcreteCVInt], ProtocolPropertyInt, True),
        (type[ConcreteCVInt], ProtocolCVInt, False),
        (type[ConcreteFClassVar], ProtocolFClassVar, False),
        (ConcreteFClassMethod, type[ProtocolFClassMethod], False),
        (ConcreteFStatic, type[ProtocolFStatic], False),
        (ConcreteFMethod, type[ProtocolFMethod], False),
        (ConcreteCVInt, type[ProtocolCVInt], False),
        (type[ConcreteFClassMethod], type[ProtocolFClassMethod], True),
        (type[ConcreteFMethod], type[ProtocolFClassMethod], False),
        (type[ConcreteFAttr], type[ProtocolFMethod], True),
        (type[ConcreteCVInt], type[ProtocolCVInt], True),
        (type[ConcreteIVInt], type[ProtocolCVInt], False),
        pytest.param(type[ConcreteFStatic], ProtocolFStatic, True, marks=DISAGREE_CLASS_METHOD),
        pytest.param(type[ConcreteFClassMethod], ProtocolFStatic, True, marks=DISAGREE_CLASS_METHOD),
        pytest.param(type[ConcreteFStatic], ProtocolFClassMethod, True, marks=DISAGREE_CLASS_METHOD),
        pytest.param(type[ConcreteFClassMethod], ProtocolFClassMethod, True, marks=DISAGREE_CLASS_METHOD),
        pytest.param(type[ConcreteFAttr], ProtocolFMethod, True, marks=DISAGREE_INSTANCE_ATTRIBUTE),
        pytest.param(type[ConcreteFStatic], ProtocolFProperty, False, marks=DISAGREE_CLASS_PROPERTY),
        pytest.param(type[ConcreteFClassMethod], ProtocolFProperty, False, marks=DISAGREE_CLASS_PROPERTY),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_class_protocol_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ProtocolCall[T](Protocol):
    def __call__(self, x: int) -> T: ...


class ProtocolCallEmpty[T](Protocol):
    def __call__(self) -> T: ...


class ProtocolCallStr(Protocol):
    def __call__(self, y: str) -> int: ...


class ProtocolCallAndF[T](Protocol):
    def __call__(self, x: int) -> T: ...
    def f(self, x: int, /) -> str: ...


class ProtocolCallOther[T](Protocol):
    def __call__(self, x: int, other: T | None = None) -> T: ...


class ConcreteInit:
    def __init__(self, x: int) -> None: ...


class ConcreteInitSub(ConcreteInit): ...


class ConcreteInitWideParam:
    def __init__(self, x: int | str) -> None: ...


class ConcreteInitStr:
    def __init__(self, x: str) -> None: ...


class ConcreteInitTwoParams:
    def __init__(self, x: int, y: int) -> None: ...


class ConcreteInitDefault:
    def __init__(self, x: int, y: int = 1) -> None: ...


class ConcreteInitOther:
    def __init__(self, z: int) -> None: ...


class ConcreteInitCall:
    def __init__(self, x: int) -> None: ...
    def __call__(self, y: str) -> int: ...  # type: ignore[empty-body]


class ConcreteInitStatic:
    def __init__(self, x: int) -> None: ...
    @staticmethod
    def f(x: int) -> str: ...  # type: ignore[empty-body]


class ConcreteInitT[T]:
    def __init__(self, x: T) -> None: ...


class ConcreteInitSelf:
    def __init__(self, x: int, other: Self | None = None) -> None: ...


class ConcreteNew:
    def __new__(cls, x: int) -> Self: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
# An instance is called with its `__call__`, not its `__init__`. These have to come before the classes below,
# as once mypy has seen a class conform to a protocol it wrongly lets the instance conform too
_class_call_1: ProtocolCall[ConcreteInit] = cast(ConcreteInit, None)  # type: ignore[assignment]
_class_call_2: ProtocolCall[ConcreteInitCall] = cast(ConcreteInitCall, None)  # type: ignore[assignment]
_class_call_3: ProtocolCallStr = cast(ConcreteInitCall, None)
# A class is called with its `__init__` without `self`, not its `__call__`, and returns an instance
_class_call_4: ProtocolCall[ConcreteInit] = cast(type[ConcreteInit], None)
_class_call_5: ProtocolCall[ConcreteInitCall] = cast(type[ConcreteInitCall], None)
_class_call_6: ProtocolCallStr = cast(type[ConcreteInitCall], None)  # type: ignore[assignment]
_class_call_7: ProtocolCall[object] = cast(type[ConcreteInit], None)
_class_call_8: ProtocolCall[ConcreteInitSub] = cast(type[ConcreteInit], None)  # type: ignore[assignment]
_class_call_9: ProtocolCall[int] = cast(type[ConcreteInit], None)  # type: ignore[assignment]
_class_call_10: ProtocolCall[ConcreteInitWideParam] = cast(type[ConcreteInitWideParam], None)
_class_call_11: ProtocolCall[ConcreteInitStr] = cast(type[ConcreteInitStr], None)  # type: ignore[assignment]
_class_call_12: ProtocolCall[ConcreteInitTwoParams] = cast(type[ConcreteInitTwoParams], None)  # type: ignore[assignment]
_class_call_13: ProtocolCall[ConcreteInitDefault] = cast(type[ConcreteInitDefault], None)
_class_call_14: ProtocolCall[ConcreteInitOther] = cast(type[ConcreteInitOther], None)  # type: ignore[assignment]
_class_call_15: ProtocolCallEmpty[ConcreteInit] = cast(type[ConcreteInit], None)  # type: ignore[assignment]
# An inherited `__init__` returns the class that was called
_class_call_16: ProtocolCall[ConcreteInitSub] = cast(type[ConcreteInitSub], None)
_class_call_17: ProtocolCall[ConcreteInit] = cast(type[ConcreteInitSub], None)
# A class with no `__init__` has the one from `object`
_class_call_18: ProtocolCallEmpty[TypeBase] = cast(type[TypeBase], None)
_class_call_19: ProtocolCallEmpty[TypeBase] = cast(type[TypeSub], None)
_class_call_20: ProtocolCall[TypeBase] = cast(type[TypeBase], None)  # type: ignore[assignment]
# The rest of the protocol is still what can be accessed on the class
_class_call_21: ProtocolCallAndF[ConcreteInitStatic] = cast(type[ConcreteInitStatic], None)
_class_call_22: ProtocolCallAndF[ConcreteInit] = cast(type[ConcreteInit], None)  # type: ignore[assignment]
# Generics
_class_call_23: ProtocolCall[ConcreteInitT[int]] = cast(type[ConcreteInitT[int]], None)
_class_call_24: ProtocolCall[ConcreteInitT[str]] = cast(type[ConcreteInitT[str]], None)  # type: ignore[assignment]
_class_call_25: ProtocolCall[ConcreteInitT[str]] = cast(type[ConcreteInitT[int]], None)  # type: ignore[assignment]
# `Self` is the class that was called
_class_call_26: ProtocolCallOther[ConcreteInitSelf] = cast(type[ConcreteInitSelf], None)
_class_call_27: ProtocolCallOther[object] = cast(type[ConcreteInitSelf], None)  # type: ignore[assignment]
# Whatever implements a protocol can have any `__init__`
_class_call_28: ProtocolCallEmpty[ProtocolStr] = cast(type[ProtocolStr], None)  # type: ignore[assignment]
# See FUTURE_NEW below
_class_call_29: ProtocolCall[ConcreteNew] = cast(type[ConcreteNew], None)
_class_call_30: ProtocolCallEmpty[ConcreteNew] = cast(type[ConcreteNew], None)  # type: ignore[assignment]

FUTURE_NEW = pytest.mark.xfail(
    raises=NotImplementedError,
    reason="FUTURE: a class with a `__new__` is called with that, and then its `__init__` when it returns an instance",
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ConcreteInit, ProtocolCall[ConcreteInit], False),
        (ConcreteInitCall, ProtocolCall[ConcreteInitCall], False),
        (ConcreteInitCall, ProtocolCallStr, True),
        (type[ConcreteInit], ProtocolCall[ConcreteInit], True),
        (type[ConcreteInitCall], ProtocolCall[ConcreteInitCall], True),
        (type[ConcreteInitCall], ProtocolCallStr, False),
        (type[ConcreteInit], ProtocolCall[object], True),
        (type[ConcreteInit], ProtocolCall[ConcreteInitSub], False),
        (type[ConcreteInit], ProtocolCall[int], False),
        (type[ConcreteInitWideParam], ProtocolCall[ConcreteInitWideParam], True),
        (type[ConcreteInitStr], ProtocolCall[ConcreteInitStr], False),
        (type[ConcreteInitTwoParams], ProtocolCall[ConcreteInitTwoParams], False),
        (type[ConcreteInitDefault], ProtocolCall[ConcreteInitDefault], True),
        (type[ConcreteInitOther], ProtocolCall[ConcreteInitOther], False),
        (type[ConcreteInit], ProtocolCallEmpty[ConcreteInit], False),
        (type[ConcreteInitSub], ProtocolCall[ConcreteInitSub], True),
        (type[ConcreteInitSub], ProtocolCall[ConcreteInit], True),
        (type[TypeBase], ProtocolCallEmpty[TypeBase], True),
        (type[TypeSub], ProtocolCallEmpty[TypeBase], True),
        (type[TypeBase], ProtocolCall[TypeBase], False),
        (type[ConcreteInitStatic], ProtocolCallAndF[ConcreteInitStatic], True),
        (type[ConcreteInit], ProtocolCallAndF[ConcreteInit], False),
        (type[ConcreteInitT[int]], ProtocolCall[ConcreteInitT[int]], True),
        (type[ConcreteInitT[str]], ProtocolCall[ConcreteInitT[str]], False),
        (type[ConcreteInitT[int]], ProtocolCall[ConcreteInitT[str]], False),
        (type[ConcreteInitSelf], ProtocolCallOther[ConcreteInitSelf], True),
        (type[ConcreteInitSelf], ProtocolCallOther[object], False),
        (type[ProtocolStr], ProtocolCallEmpty[ProtocolStr], False),
        pytest.param(type[ConcreteNew], ProtocolCall[ConcreteNew], True, marks=FUTURE_NEW),
        pytest.param(type[ConcreteNew], ProtocolCallEmpty[ConcreteNew], False, marks=FUTURE_NEW),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_class_call_protocol_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ProtocolLen(Protocol):
    def __len__(self) -> int: ...


class ProtocolLenT[T](Protocol):
    def __len__(self) -> T: ...


class ProtocolGetItem[T](Protocol):
    def __getitem__(self, key: int, /) -> T: ...


class ProtocolNext[T](Protocol):
    def __next__(self) -> T: ...


class ProtocolIter[T](Protocol):
    def __iter__(self) -> ProtocolNext[T]: ...


# result: b = cast(a, None)
# A tuple has the attributes of the class `tuple`
_tuple_protocol_1: ProtocolLen = cast(tuple[int, str], None)
_tuple_protocol_2: ProtocolLen = cast(tuple[int, ...], None)
_tuple_protocol_3: ProtocolStr = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_4: ProtocolIVInt = cast(tuple[int, str], None)  # type: ignore[assignment]
# The class's type arg is the union of the tuple's elements
_tuple_protocol_5: ProtocolGetItem[int | str] = cast(tuple[int, str], None)
_tuple_protocol_6: ProtocolGetItem[int] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_7: ProtocolGetItem[str] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_8: ProtocolGetItem[int] = cast(tuple[int, int], None)
_tuple_protocol_9: ProtocolGetItem[int | str] = cast(tuple[int], None)
_tuple_protocol_10: ProtocolGetItem[TypeBase] = cast(tuple[TypeSub, TypeBase], None)
_tuple_protocol_11: ProtocolGetItem[TypeSub] = cast(tuple[TypeSub, TypeBase], None)  # type: ignore[assignment]
_tuple_protocol_12: ProtocolGetItem[int] = cast(tuple[int, ...], None)
_tuple_protocol_13: ProtocolGetItem[int | str] = cast(tuple[int, ...], None)
_tuple_protocol_14: ProtocolGetItem[int] = cast(tuple[int | str, ...], None)  # type: ignore[assignment]
_tuple_protocol_15: ProtocolIter[int | str] = cast(tuple[int, str], None)
_tuple_protocol_16: ProtocolIter[int] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_17: ProtocolIter[int | str] = cast(tuple[int, ...], None)
_tuple_protocol_18: ProtocolIter[int] = cast(tuple[int | str, ...], None)  # type: ignore[assignment]
# Tuples of tuples
_tuple_protocol_19: ProtocolGetItem[ProtocolLen] = cast(tuple[tuple[int, str], tuple[str, ...]], None)
_tuple_protocol_20: ProtocolGetItem[ProtocolGetItem[int]] = cast(tuple[tuple[int, int], tuple[int, ...]], None)
_tuple_protocol_21: ProtocolGetItem[ProtocolGetItem[int]] = cast(tuple[tuple[int, int], tuple[int, str]], None)  # type: ignore[assignment]
# Unions
_tuple_protocol_22: ProtocolLen = cast(tuple[int] | tuple[str, ...], None)
_tuple_protocol_23: ProtocolGetItem[int] = cast(tuple[int] | tuple[str, ...], None)  # type: ignore[assignment]
_tuple_protocol_24: ProtocolStr | ProtocolLen = cast(tuple[int], None)
_tuple_protocol_25: ProtocolStr | ProtocolIVInt = cast(tuple[int], None)  # type: ignore[assignment]
# A protocol is never a tuple
_tuple_protocol_26: tuple[int, ...] = cast(ProtocolLen, None)  # type: ignore[assignment]
_tuple_protocol_27: tuple[int, ...] = cast(ProtocolGetItem[int], None)  # type: ignore[assignment]
# The typeshed's `Iterable`, which is recursive: `Iterator.__iter__` returns an `Iterator`
_tuple_protocol_28: Iterable[int | str] = cast(tuple[int, str], None)
_tuple_protocol_29: Iterable[int | str] = cast(tuple[int], None)
_tuple_protocol_30: Iterable[int] = cast(tuple[int, str], None)  # type: ignore[assignment]
# The empty tuple, see `test_issubtype_tuple_protocol_empty`
_tuple_protocol_31: ProtocolLen = cast(tuple[()], None)
_tuple_protocol_32: ProtocolGetItem[int] = cast(tuple[()], None)
_tuple_protocol_33: ProtocolStr = cast(tuple[()], None)  # type: ignore[assignment]
# The length of a tuple, see DISAGREE_TUPLE_LEN below
_tuple_protocol_34: ProtocolLenT[int] = cast(tuple[int, str], None)
_tuple_protocol_35: ProtocolLenT[str] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_36: ProtocolLenT[Literal[3]] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_37: ProtocolLenT[Literal[2]] = cast(tuple[int, str] | tuple[int], None)  # type: ignore[assignment]
_tuple_protocol_38: ProtocolLenT[Literal[2]] = cast(tuple[int, ...], None)  # type: ignore[assignment]
_tuple_protocol_39: ProtocolLenT[Literal[2]] = cast(tuple[()], None)  # type: ignore[assignment]
_tuple_protocol_40: ProtocolLenT[Literal[2]] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_41: ProtocolLenT[Literal[2, 3]] = cast(tuple[int, str], None)  # type: ignore[assignment]
_tuple_protocol_42: ProtocolLenT[Literal[2]] = cast(tuple[int, str] | tuple[str, int], None)  # type: ignore[assignment]
_tuple_protocol_43: ProtocolLenT[Literal[0]] = cast(tuple[()], None)  # type: ignore[assignment]

DISAGREE_TUPLE_LEN = pytest.mark.xfail(
    reason="DISAGREE: mypy has `__len__` return `int` for every tuple, like `ty`, "
    "we have it return `Literal[2]` for `tuple[int, str]`, so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (tuple[int, str], ProtocolLen, True),
        (tuple[int, ...], ProtocolLen, True),
        (tuple[int, str], ProtocolStr, False),
        (tuple[int, str], ProtocolIVInt, False),
        (tuple[int, str], ProtocolGetItem[int | str], True),
        (tuple[int, str], ProtocolGetItem[int], False),
        (tuple[int, str], ProtocolGetItem[str], False),
        (tuple[int, int], ProtocolGetItem[int], True),
        (tuple[int], ProtocolGetItem[int | str], True),
        (tuple[TypeSub, TypeBase], ProtocolGetItem[TypeBase], True),
        (tuple[TypeSub, TypeBase], ProtocolGetItem[TypeSub], False),
        (tuple[int, ...], ProtocolGetItem[int], True),
        (tuple[int, ...], ProtocolGetItem[int | str], True),
        (tuple[int | str, ...], ProtocolGetItem[int], False),
        (tuple[int, str], ProtocolIter[int | str], True),
        (tuple[int, str], ProtocolIter[int], False),
        (tuple[int, ...], ProtocolIter[int | str], True),
        (tuple[int | str, ...], ProtocolIter[int], False),
        (tuple[tuple[int, str], tuple[str, ...]], ProtocolGetItem[ProtocolLen], True),
        (tuple[tuple[int, int], tuple[int, ...]], ProtocolGetItem[ProtocolGetItem[int]], True),
        (tuple[tuple[int, int], tuple[int, str]], ProtocolGetItem[ProtocolGetItem[int]], False),
        (tuple[int] | tuple[str, ...], ProtocolLen, True),
        (tuple[int] | tuple[str, ...], ProtocolGetItem[int], False),
        (tuple[int], ProtocolStr | ProtocolLen, True),
        (tuple[int], ProtocolStr | ProtocolIVInt, False),
        (ProtocolLen, tuple[int, ...], False),
        (ProtocolGetItem[int], tuple[int, ...], False),
        (tuple[int, str], Iterable[int | str], True),
        (tuple[int], Iterable[int | str], True),
        (tuple[int, str], Iterable[int], False),
        (tuple[int, str], ProtocolLenT[int], True),
        (tuple[int, str], ProtocolLenT[str], False),
        (tuple[int, str], ProtocolLenT[Literal[3]], False),
        (tuple[int, str] | tuple[int], ProtocolLenT[Literal[2]], False),
        (tuple[int, ...], ProtocolLenT[Literal[2]], False),
        pytest.param(tuple[int, str], ProtocolLenT[Literal[2]], False, marks=DISAGREE_TUPLE_LEN),
        pytest.param(tuple[int, str], ProtocolLenT[Literal[2, 3]], False, marks=DISAGREE_TUPLE_LEN),
        pytest.param(tuple[int, str] | tuple[str, int], ProtocolLenT[Literal[2]], False, marks=DISAGREE_TUPLE_LEN),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_tuple_protocol_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.tuple, Iterator)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


@pytest.mark.parametrize(
    "b, expected",
    [
        (ProtocolLen, True),
        (ProtocolGetItem[int], True),
        (ProtocolStr, False),
        (ProtocolLenT[Literal[2]], False),
        pytest.param(ProtocolLenT[Literal[0]], False, marks=DISAGREE_TUPLE_LEN),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_tuple_protocol_empty(b: m.MetaType, expected: bool) -> None:
    # `runtime` cannot convert `tuple[()]`, as it has no args
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.tuple, Iterator)
    actual = subtype.issubtype(r, m.Tuple.make(()), runtime.convert_and_add(r, s, b))
    assert (actual is None) == expected, repr(actual)


class ProtocolHash(Protocol):
    def __hash__(self) -> int: ...


class ProtocolHashStr(Protocol):
    def __hash__(self) -> str: ...  # type: ignore[override]


class ProtocolEq(Protocol):
    def __eq__(self, other: object, /) -> bool: ...


class ConcreteEqInt:
    def __eq__(self, other: int, /) -> bool: ...  # type: ignore[override,empty-body]


class ConcreteOfProtocol(ProtocolStr): ...


# result: b = cast(a, None)
# Every class has the attributes of `object`
_object_1: ProtocolHash = cast(TypeBase, None)
_object_2: ProtocolHashStr = cast(TypeBase, None)  # type: ignore[assignment]
_object_3: ProtocolEq = cast(TypeBase, None)
_object_4: ProtocolHash = cast(tuple[int, str], None)
# Unless it has its own
_object_5: ProtocolEq = cast(ConcreteEqInt, None)  # type: ignore[assignment]
# A class with only protocols as its bases does too, a protocol is still only its members
_object_6: ProtocolHash = cast(ConcreteOfProtocol, None)
_object_7: ProtocolStr = cast(ConcreteOfProtocol, None)
_object_8: ProtocolStr = cast(TypeBase, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (TypeBase, ProtocolHash, True),
        (TypeBase, ProtocolHashStr, False),
        (TypeBase, ProtocolEq, True),
        (tuple[int, str], ProtocolHash, True),
        (ConcreteEqInt, ProtocolEq, False),
        (ConcreteOfProtocol, ProtocolHash, True),
        (ConcreteOfProtocol, ProtocolStr, True),
        (TypeBase, ProtocolStr, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_object_protocol_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.tuple)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ConcreteIterator:
    def __next__(self) -> int:
        return 1

    def __iter__(self) -> ConcreteIterator:
        return self


class ConcreteIteratorT[T]:
    def __next__(self) -> T: ...  # type: ignore[empty-body]

    def __iter__(self) -> ConcreteIteratorT[T]:
        return self


class ConcreteIteratorOther:
    def __next__(self) -> int:
        return 1

    def __iter__(self) -> ConcreteIteratorT[str]:
        return ConcreteIteratorT()


class ProtocolPing(Protocol):
    def ping(self) -> ProtocolPong: ...


class ProtocolPong(Protocol):
    def pong(self) -> ProtocolPing: ...


class ConcretePing:
    def ping(self) -> ConcretePong:
        return ConcretePong()


class ConcretePong:
    def pong(self) -> ConcretePing:
        return ConcretePing()


class ConcretePingOther:
    def ping(self) -> ConcretePongOther:
        return ConcretePongOther()


class ConcretePongOther:
    def pong(self) -> int:
        return 1


class ProtocolLoop(Protocol):
    def loop(self) -> ProtocolLoop: ...
    def stop(self) -> int: ...


class ConcreteLoop:
    def loop(self) -> ConcreteLoopStop:
        return ConcreteLoopStop()


class ConcreteLoopStop:
    def loop(self) -> ConcreteLoop:
        return ConcreteLoop()

    def stop(self) -> int:
        return 1


class ProtocolEqual(Protocol):
    def equal(self, other: ProtocolEqual) -> bool: ...


class ConcreteEqual:
    def equal(self, other: ConcreteEqual) -> bool:
        return True


class ConcreteEqualWide:
    def equal(self, other: ProtocolEqual) -> bool:
        return True


class ProtocolSwap[T, U](Protocol):
    def swap(self) -> ProtocolSwap[U, T]: ...
    def first(self) -> T: ...


class ConcreteSwap[T, U]:
    def swap(self) -> ConcreteSwap[U, T]:
        return ConcreteSwap()

    def first(self) -> T: ...  # type: ignore[empty-body]


class ProtocolNest[T](Protocol):
    def nest(self) -> ProtocolNest[list[T]]: ...


class ConcreteNest[T]:
    def nest(self) -> ConcreteNest[list[T]]:
        return ConcreteNest()


def first_of[T](x: Iterator[T]) -> T:
    return x.__next__()


# result: b = cast(a, None), or b = a for a function
# A member of a recursive protocol gets back to the comparison that it is a part of, which is taken to hold
_recursive_1: Iterator[int] = cast(ConcreteIterator, None)
_recursive_2: Iterator[str] = cast(ConcreteIterator, None)  # type: ignore[assignment]
_recursive_3: Iterable[int] = cast(ConcreteIterator, None)
_recursive_4: Iterator[int | str] = cast(ConcreteIteratorT[int], None)
_recursive_5: Iterator[int] = cast(ConcreteIteratorT[str], None)  # type: ignore[assignment]
_recursive_6: Iterator[Iterator[int]] = cast(ConcreteIteratorT[ConcreteIterator], None)
_recursive_7: Iterator[Iterator[str]] = cast(ConcreteIteratorT[ConcreteIterator], None)  # type: ignore[assignment]
_recursive_8: Callable[[ConcreteIterator], int] = first_of
_recursive_9: Callable[[ConcreteIterator], str] = first_of  # type: ignore[assignment]
# Only that comparison is, not the others that it gets to
_recursive_10: Iterator[int] = cast(ConcreteIteratorOther, None)  # type: ignore[assignment]
# It can get back to it through another protocol
_recursive_11: ProtocolPing = cast(ConcretePing, None)
_recursive_12: ProtocolPing = cast(ConcretePingOther, None)  # type: ignore[assignment]
# Or through a parameter
_recursive_13: ProtocolEqual = cast(ConcreteEqualWide, None)
_recursive_14: ProtocolEqual = cast(ConcreteEqual, None)  # type: ignore[assignment]
# Or with its type args moved around
_recursive_15: ProtocolSwap[int, str] = cast(ConcreteSwap[int, str], None)
_recursive_16: ProtocolSwap[int, str] = cast(ConcreteSwap[int, int], None)  # type: ignore[assignment]
# One that only holds while another is taken to does not when that one turns out not to
_recursive_17: ProtocolLoop = cast(ConcreteLoop, None)  # type: ignore[assignment]
_recursive_18: ProtocolLoop = cast(ConcreteLoopStop, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (ConcreteIterator, Iterator[int], True),
        (ConcreteIterator, Iterator[str], False),
        (ConcreteIterator, Iterable[int], True),
        (ConcreteIteratorT[int], Iterator[int | str], True),
        (ConcreteIteratorT[str], Iterator[int], False),
        (ConcreteIteratorT[ConcreteIterator], Iterator[Iterator[int]], True),
        (ConcreteIteratorT[ConcreteIterator], Iterator[Iterator[str]], False),
        (first_of, Callable[[ConcreteIterator], int], True),
        (first_of, Callable[[ConcreteIterator], str], False),
        (ConcreteIteratorOther, Iterator[int], False),
        (ConcretePing, ProtocolPing, True),
        (ConcretePingOther, ProtocolPing, False),
        (ConcreteEqualWide, ProtocolEqual, True),
        (ConcreteEqual, ProtocolEqual, False),
        (ConcreteSwap[int, str], ProtocolSwap[int, str], True),
        (ConcreteSwap[int, int], ProtocolSwap[int, str], False),
        (ConcreteLoop, ProtocolLoop, False),
        (ConcreteLoopStop, ProtocolLoop, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_recursive_protocol_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.list, builtins.object, Iterator)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_issubtype_recursive_protocol_growing() -> None:
    # FUTURE: a protocol whose type args grow as it recurses never gets back to a comparison that is in progress.
    # mypy takes minutes to crash on these too, so there is no `ProtocolNest[int] = cast(ConcreteNest[int], None)`
    r, s = helpers.registry(builtins.int, builtins.list, builtins.object)
    with pytest.raises(RecursionError):
        helpers.issubtype(r, s, ConcreteNest[int], ProtocolNest[int])
