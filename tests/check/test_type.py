"""`type[C]` is the class object of `C`, which is what can be read from the class and what calling it constructs.

`m.Type.t` is a `m.MetaTypeAllowedInType`, which is where what is read from the class object is looked up. The class
object of a type var is that of its bound, where `Self` and what calling it constructs are the type var (see
`concrete.concrete`). One with constraints is whichever one of them, so it is that of each one (see
`subtype._narrowed`).

A callable is the same as a protocol with a `__call__`: how it is constructed is not known, so its class object cannot
be called, and the `__call__` that is read from it is not bound.

`type[Alias]` is `type[...]` of what the alias is, which is looked up as `_issubtype` gets to it (see
`test_type_aliases`). An alias can be of anything, so that is where `canonicalize` flips a union (`type[A | B]` is
`type[A] | type[B]`), which `runtime` does itself for a union that is not in an alias.

`type[Any]` (which a bare `type` is) has nowhere to look anything up, so is its own `m.TypeAny`. It is compatible with
every class object, can be called with anything and has every attribute. It is also what `type[T]` is once `T` is `Any`.

A method read from a class is not bound, which is the same when the class is a protocol. They are not what the class
of an implementation of the protocol has to have, so `issubtype_protocol` leaves them out (`ConcreteField.unbound`).
"""

from __future__ import annotations
import types
from typing import Any, Callable, ClassVar, Literal, Protocol, Self, cast
from slypy import check, metatypes as m, runtime

import pytest
from slypy.check import concrete
from slypy.typeshed import builtins
from tests import helpers


class TypeBase: ...


class TypeSub(TypeBase): ...


class TypeSubSub(TypeSub): ...


class TypeOther: ...


# result: b = cast(a, None)
_type_1: type[TypeBase] = cast(type[TypeBase], None)
_type_2: type[TypeBase] = cast(type[TypeSub], None)
_type_3: type[TypeBase] = cast(type[TypeSubSub], None)
_type_4: type[TypeSub] = cast(type[TypeBase], None)  # type: ignore[assignment]
_type_5: type[TypeOther] = cast(type[TypeSub], None)  # type: ignore[assignment]
_type_6: type[TypeBase] = cast(type[TypeOther], None)  # type: ignore[assignment]
_type_7: type[int | str] = cast(type[int], None)
_type_8: type[int | str] = cast(type[str], None)
_type_9: type[int] = cast(type[int | str], None)  # type: ignore[assignment]
_type_10: type[int] = cast(type[bool], None)
_type_11: type[bool] = cast(type[int], None)  # type: ignore[assignment]
_type_12: type[object] = cast(type[TypeBase], None)
_type_13: type[TypeBase] = cast(type[object], None)  # type: ignore[assignment]
_type_14: TypeBase = cast(type[TypeBase], None)  # type: ignore[assignment]
_type_15: type[TypeBase] = cast(TypeBase, None)  # type: ignore[assignment]
_type_16: int = cast(type[int], None)  # type: ignore[assignment]
_type_17: type[int] = cast(int, None)  # type: ignore[assignment]
_type_18: type = cast(type[TypeBase], None)
_type_19: tuple[type[TypeBase], int] = cast(tuple[type[TypeSub], int], None)
_type_20: type[tuple[int | str]] = cast(type[tuple[int]], None)
_type_21: type[tuple[int]] = cast(type[tuple[int | str]], None)  # type: ignore[assignment]
_type_22: type[tuple[int, ...]] = cast(type[tuple[int, int]], None)
_type_23: type[tuple[int, int]] = cast(type[tuple[int, ...]], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[TypeBase], type[TypeBase], True),
        (type[TypeSub], type[TypeBase], True),
        (type[TypeSubSub], type[TypeBase], True),
        (type[TypeBase], type[TypeSub], False),
        (type[TypeSub], type[TypeOther], False),
        (type[TypeOther], type[TypeBase], False),
        (type[int], type[int | str], True),
        (type[str], type[int | str], True),
        (type[int | str], type[int], False),
        (type[bool], type[int], True),
        (type[int], type[bool], False),
        (type[TypeBase], type[object], True),
        (type[object], type[TypeBase], False),
        (type[TypeBase], TypeBase, False),
        (TypeBase, type[TypeBase], False),
        (type[int], int, False),
        (int, type[int], False),
        (type[TypeBase], type, True),
        (tuple[type[TypeSub], int], tuple[type[TypeBase], int], True),
        (type[tuple[int]], type[tuple[int | str]], True),
        (type[tuple[int | str]], type[tuple[int]], False),
        (type[tuple[int, int]], type[tuple[int, ...]], True),
        (type[tuple[int, ...]], type[tuple[int, int]], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_types_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object)
    # runtime.convert_and_add(r, s, builtins.type)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ProtocolCall[T](Protocol):
    def __call__(self, x: int) -> T: ...


class ProtocolX(Protocol):
    x: int


class ProtocolF(Protocol):
    def f(self, x: int) -> str: ...


class ProtocolFUnbound(Protocol):
    def f(self, obj: ConcreteF, x: int, /) -> str: ...


class ProtocolSelf(Protocol):
    def clone(self) -> Self: ...
    @classmethod
    def make(cls) -> Self: ...


class ProtocolGeneric[T](Protocol):
    def g(self, x: T) -> T: ...


class ProtocolMake(Protocol):
    def make(self) -> ConcreteInit: ...


class ConcreteF:
    def f(self, x: int) -> str: ...  # type: ignore[empty-body]


class ConcreteInit:
    tag: ClassVar[int] = 1

    def __init__(self, x: int) -> None: ...

    def clone(self) -> Self:
        return self

    @classmethod
    def make(cls) -> Self:
        return cls(1)


class ConcreteInitSub(ConcreteInit): ...


class ConcreteInitSelf:
    def __init__(self, other: Self) -> None: ...


# result: b = cast(a, None)
# `type[Any]` is compatible with every class object, in both directions. A bare `type` is `type[Any]`
_type_any_1: type[ConcreteF] = cast(type[Any], None)
_type_any_2: type[Any] = cast(type[ConcreteF], None)
_type_any_3: type[ConcreteF] = cast(type, None)
_type_any_4: type = cast(type[ConcreteF], None)
_type_any_5: type[Any] = cast(type, None)
_type_any_6: type = cast(type[Any], None)
_type_any_7: type[ProtocolF] = cast(type[Any], None)
_type_any_8: type = cast(type[ProtocolF], None)
# It is still a class object, which an instance is not
_type_any_9: type[Any] = cast(ConcreteF, None)  # type: ignore[assignment]
_type_any_10: type = cast(ConcreteF, None)  # type: ignore[assignment]
_type_any_11: ConcreteF = cast(type[Any], None)  # type: ignore[assignment]
_type_any_12: object = cast(type[Any], None)
# It can be called with anything, and has every attribute
_type_any_13: Callable[[int], str] = cast(type[Any], None)
_type_any_14: Callable[..., ConcreteF] = cast(type, None)


def _type_any_15(cls: type[Any]) -> None:
    _: int = cls.anything


# See DISAGREE_TYPE_ANY_PROTOCOL below
_type_any_16: ProtocolF = cast(type[Any], None)  # type: ignore[assignment]
_type_any_17: ProtocolCall[int] = cast(type[Any], None)  # type: ignore[assignment]
_type_any_18: ProtocolX = cast(type, None)  # type: ignore[assignment]


class GenericType[T]:
    cls: type[T]


def construct[T](cls: type[T]) -> T: ...  # type: ignore[empty-body]
def construct_bound[T: ConcreteF](cls: type[T]) -> T: ...  # type: ignore[empty-body]
def takes_type_any(cls: type[Any]) -> int: ...  # type: ignore[empty-body]


# `type[T]` is `type[Any]` once `T` is `Any`
def _type_any_19(x: GenericType[Any]) -> type[ConcreteF]:
    return x.cls


# result: b = a
# As a parameter it is still `Any`, which is what `T` is solved to
_type_any_20: Callable[[type[Any]], int] = construct
_type_any_21: Callable[[type], int] = construct
_type_any_22: Callable[[type[Any]], int] = construct_bound
_type_any_23: Callable[[type[ConcreteF]], int] = takes_type_any
_type_any_24: Callable[[ConcreteF], int] = takes_type_any  # type: ignore[assignment]

DISAGREE_TYPE_ANY_PROTOCOL = pytest.mark.xfail(
    reason="DISAGREE: mypy only has the class object of a class conform to a protocol, so `type[Any]` never does. "
    "We have `Any` compatible with everything wherever it is (as `ty` does for `type[Any]`), so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[Any], type[ConcreteF], True),
        (type[ConcreteF], type[Any], True),
        (type, type[ConcreteF], True),
        (type[ConcreteF], type, True),
        (type, type[Any], True),
        (type[Any], type, True),
        (type[Any], type[ProtocolF], True),
        (type[ProtocolF], type, True),
        (ConcreteF, type[Any], False),
        (ConcreteF, type, False),
        (type[Any], ConcreteF, False),
        (type[Any], object, True),
        (type[Any], Callable[[int], str], True),
        (type, Callable[..., ConcreteF], True),
        (construct, Callable[[type[Any]], int], True),
        (construct, Callable[[type], int], True),
        (construct_bound, Callable[[type[Any]], int], True),
        (takes_type_any, Callable[[type[ConcreteF]], int], True),
        (takes_type_any, Callable[[ConcreteF], int], False),
        pytest.param(type[Any], ProtocolF, False, marks=DISAGREE_TYPE_ANY_PROTOCOL),
        pytest.param(type[Any], ProtocolCall[int], False, marks=DISAGREE_TYPE_ANY_PROTOCOL),
        pytest.param(type, ProtocolX, False, marks=DISAGREE_TYPE_ANY_PROTOCOL),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_any_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_type_any() -> None:
    r, s = helpers.registry(builtins.int)
    assert runtime.convert_and_add(r, s, type[Any]) == m.TypeAny()
    assert runtime.convert_and_add(r, s, type) == m.TypeAny()
    assert concrete.as_callable(r, m.TypeAny()) == m.Callable(parameters=m.AnyParameters(), returns=m.Any())
    assert helpers.issubtype_attr(r, s, type[Any], "anything", int) is None
    # `type[T]` where `T` is specialized with `Any`
    generic = runtime.convert_and_add(r, s, GenericType[Any])
    assert isinstance(generic, m.ClassSpecialized)
    assert concrete.concrete(r, generic).attributes["cls"].t == m.TypeAny()
    assert helpers.issubtype_attr(r, s, GenericType[Any], "cls", type[ConcreteF]) is None
    # What the DISAGREE above is
    assert helpers.issubtype(r, s, type[Any], ProtocolF) is None
    assert helpers.issubtype(r, s, type, ProtocolX) is None


# result: b = a
# A method read from `type[P]` is not bound, the same as from any other class object
_type_protocol_1: Callable[[ConcreteF, int], str] = ProtocolF.f
_type_protocol_2: Callable[[ProtocolF, int], str] = ProtocolF.f
_type_protocol_3: Callable[[int], str] = ProtocolF.f  # type: ignore[assignment]
_type_protocol_4: Callable[[ProtocolGeneric[int], int], int] = ProtocolGeneric[int].g
_type_protocol_5: Callable[[ProtocolGeneric[int], str], int] = ProtocolGeneric[int].g  # type: ignore[assignment]
# Its `self` is whatever implements the protocol
_type_protocol_6: Callable[[ConcreteInit, int], str] = ProtocolF.f  # type: ignore[assignment]
_type_protocol_7: Callable[[ConcreteInit], ConcreteInit] = ProtocolSelf.clone
_type_protocol_8: Callable[[ConcreteInit], ConcreteInitSub] = ProtocolSelf.clone  # type: ignore[assignment]
# A classmethod is bound to the class
_type_protocol_9: Callable[[], ProtocolSelf] = ProtocolSelf.make
_type_protocol_10: Callable[[ProtocolSelf], ProtocolSelf] = ProtocolSelf.make  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (type[ProtocolF], "f", Callable[[ConcreteF, int], str], True),
        (type[ProtocolF], "f", Callable[[ProtocolF, int], str], True),
        (type[ProtocolF], "f", Callable[[int], str], False),
        (type[ProtocolGeneric[int]], "g", Callable[[ProtocolGeneric[int], int], int], True),
        (type[ProtocolGeneric[int]], "g", Callable[[ProtocolGeneric[int], str], int], False),
        (type[ProtocolF], "f", Callable[[ConcreteInit, int], str], False),
        (type[ProtocolSelf], "clone", Callable[[ConcreteInit], ConcreteInit], True),
        (type[ProtocolSelf], "clone", Callable[[ConcreteInit], ConcreteInitSub], False),
        (type[ProtocolSelf], "make", Callable[[], ProtocolSelf], True),
        (type[ProtocolSelf], "make", Callable[[ProtocolSelf], ProtocolSelf], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_protocol_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


# result: b = cast(a, None)
# So the class object of a protocol conforms to another protocol with what can be read from it
_type_protocol_e2e_1: ProtocolFUnbound = cast(type[ProtocolF], None)
_type_protocol_e2e_2: ProtocolF = cast(type[ProtocolF], None)  # type: ignore[assignment]
_type_protocol_e2e_3: ProtocolMake = cast(type[ProtocolSelf], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[ProtocolF], ProtocolFUnbound, True),
        (type[ProtocolF], ProtocolF, False),
        (type[ProtocolSelf], ProtocolMake, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_protocol_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_type_protocol_unbound() -> None:
    # Only the methods are not bound, and so not what the class of an implementation has to have
    r, s = helpers.registry()
    cls = runtime.convert_and_add(r, s, type[ProtocolSelf])
    assert isinstance(cls, m.Type)
    ts = concrete.concrete(r, cls).attributes
    assert {k: t.unbound for k, t in ts.items()} == {"clone": True, "make": False}


# result: return cls
# The class object of a type var is the class object of its bound
def _type_var_1[T: ConcreteInit](cls: type[T]) -> type[ConcreteInit]:
    return cls


def _type_var_2[T: ConcreteInit](cls: type[T]) -> type[ConcreteInitSub]:
    return cls  # type: ignore[return-value]


def _type_var_3[T: ConcreteInit](cls: type[T]) -> type[T]:
    return cls


def _type_var_4[T: ConcreteInit](cls: type[ConcreteInit]) -> type[T]:
    return cls  # type: ignore[return-value]


def _type_var_5[T: ConcreteInit](cls: type[T]) -> type:
    return cls


def _type_var_6[T: ConcreteInit](cls: type[T]) -> ProtocolMake:
    return cls


def _type_var_7[T: ConcreteInit](cls: type[T]) -> ProtocolF:
    return cls  # type: ignore[return-value]


def _type_var_8[T: ProtocolF](cls: type[T]) -> ProtocolFUnbound:
    return cls


# Calling it constructs the type var, with the `__init__` of its bound
def _type_var_9[T: ConcreteInit](cls: type[T]) -> ProtocolCall[ConcreteInit]:
    return cls


def _type_var_10[T: ConcreteInit](cls: type[T]) -> ProtocolCall[ConcreteInitSub]:
    return cls  # type: ignore[return-value]


def _type_var_11[T: ConcreteInit](cls: type[T]) -> Callable[[int], T]:
    return cls


def _type_var_12[T: ConcreteInit](cls: type[T]) -> Callable[[int], ConcreteInitSub]:
    return cls  # type: ignore[return-value]


def _type_var_13[T](cls: type[T]) -> Callable[[], T]:
    return cls


# See DISAGREE_TYPE_VAR_CALL below
def _type_var_14[T: ConcreteInit](cls: type[T]) -> ProtocolCall[T]:
    return cls  # type: ignore[return-value]


def _type_var_15[T: ConcreteInit](cls: type[T]) -> Callable[[str], T]:
    return cls


def _type_var_16[T](cls: type[T]) -> Callable[[int], T]:
    return cls


# See FUTURE_TYPE_VAR_BOUND below
def _type_var_17[T: Any](cls: type[T]) -> Callable[[int], T]:
    return cls


# `Self` in that `__init__` is the type var too, see DISAGREE_TYPE_VAR_CALL below
def _type_var_18[T: ConcreteInitSelf](cls: type[T]) -> Callable[[T], T]:
    return cls


def _type_var_19[T: ConcreteInitSelf](cls: type[T]) -> Callable[[ConcreteInitSelf], T]:
    return cls


# The class object of a type var with constraints is that of each one, which is still what calling it constructs
def _type_var_20[T: (ConcreteInit, ConcreteInitSub)](cls: type[T]) -> type[ConcreteInit | ConcreteInitSub]:
    return cls


def _type_var_21[T: (ConcreteInit, ConcreteInitSub)](cls: type[T]) -> type[ConcreteInitSub]:
    return cls  # type: ignore[return-value]


def _type_var_22[T: (ConcreteInit, ConcreteInitSub)](cls: type[T]) -> Callable[[int], T]:
    return cls


def _type_var_23[T: (ConcreteInit, ConcreteInitSub)](cls: type[T]) -> Callable[[int], ConcreteInitSub]:
    return cls  # type: ignore[return-value]


def _type_var_24[T: (ConcreteInit, ConcreteInitSub)](cls: type[T]) -> ProtocolCall[T]:
    return cls


DISAGREE_TYPE_VAR_CALL = pytest.mark.xfail(
    reason="DISAGREE: mypy has calling `type[T]` construct the bound of `T` when it is compared to a protocol, and "
    "doesn't look at `__init__` at all when it is compared to a `Callable`. We have it construct `T` with the "
    "`__init__` of its bound (like `ty`), so `ProtocolCall[T]` is `True` and the wrong parameters are `False`"
)
FUTURE_TYPE_VAR_BOUND = pytest.mark.xfail(
    raises=NotImplementedError,
    reason="FUTURE: the class object of a type var with a union or `Any` as its bound",
)


@pytest.mark.parametrize(
    "f, expected",
    [
        (_type_var_1, True),
        (_type_var_2, False),
        (_type_var_3, True),
        (_type_var_4, False),
        (_type_var_5, True),
        (_type_var_6, True),
        (_type_var_7, False),
        (_type_var_8, True),
        (_type_var_9, True),
        (_type_var_10, False),
        (_type_var_11, True),
        (_type_var_12, False),
        (_type_var_13, True),
        pytest.param(_type_var_14, False, marks=DISAGREE_TYPE_VAR_CALL),
        pytest.param(_type_var_15, True, marks=DISAGREE_TYPE_VAR_CALL),
        pytest.param(_type_var_16, True, marks=DISAGREE_TYPE_VAR_CALL),
        pytest.param(_type_var_17, True, marks=FUTURE_TYPE_VAR_BOUND),
        (_type_var_18, True),
        pytest.param(_type_var_19, True, marks=DISAGREE_TYPE_VAR_CALL),
        (_type_var_20, True),
        (_type_var_21, False),
        (_type_var_22, True),
        (_type_var_23, False),
        (_type_var_24, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_of_type_var(f: types.FunctionType, expected: bool) -> None:
    # `return cls` is the type of the parameter being a subtype of what is returned
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    fn = r.get(runtime.assert_name_fn(runtime.convert_and_add(r, s, f)))
    assert isinstance(fn.parameters, tuple)
    [cls] = fn.parameters
    actual = check.issubtype(r, cls.t, fn.returns)
    assert (actual is None) == expected, repr(actual)


def test_type_of_type_var_init() -> None:
    # What the DISAGREE above is
    r, s = helpers.registry(builtins.int, builtins.NoneType)
    fn = r.get(runtime.assert_name_fn(runtime.convert_and_add(r, s, _type_var_11)))
    assert isinstance(fn.parameters, tuple)
    [cls] = fn.parameters
    [t] = fn.type_vars
    assert concrete.as_callable(r, cls.t) == m.Callable(
        name=m.FnName("tests.check.test_type->ConcreteInit.__init__"),
        parameters=(m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="x", t=m.ClassName("builtins->int")),),
        returns=t,
    )


# result: return cls.attr
# What is read from it is read from the class object of its bound, where `Self` is the type var
def _type_var_attr_1[T: ConcreteInit](cls: type[T]) -> Callable[[], T]:
    return cls.make


def _type_var_attr_2[T: ConcreteInit](cls: type[T]) -> Callable[[], ConcreteInitSub]:
    return cls.make  # type: ignore[return-value]


def _type_var_attr_3[T: ConcreteInit](cls: type[T]) -> Callable[[T], T]:
    return cls.clone


def _type_var_attr_4[T: ConcreteInit](cls: type[T]) -> Callable[[], T]:
    return cls.clone  # type: ignore[return-value]


def _type_var_attr_5[T: ConcreteInit](cls: type[T]) -> int:
    return cls.tag


def _type_var_attr_6[T: ConcreteInit](cls: type[T]) -> str:
    return cls.tag  # type: ignore[return-value]


# From the class object of each constraint, when it has them
def _type_var_attr_7[T: (ConcreteInit, ConcreteInitSub)](cls: type[T]) -> Callable[[], T]:
    return cls.make


def _type_var_attr_8[T: (ConcreteInit, ConcreteInitSub)](cls: type[T]) -> Callable[[], ConcreteInitSub]:
    return cls.make  # type: ignore[return-value]


@pytest.mark.parametrize(
    "f, attr, expected",
    [
        (_type_var_attr_1, "make", True),
        (_type_var_attr_2, "make", False),
        (_type_var_attr_3, "clone", True),
        (_type_var_attr_4, "clone", False),
        (_type_var_attr_5, "tag", True),
        (_type_var_attr_6, "tag", False),
        (_type_var_attr_7, "make", True),
        (_type_var_attr_8, "make", False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_of_type_var_attributes(f: types.FunctionType, attr: str, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    fn = r.get(runtime.assert_name_fn(runtime.convert_and_add(r, s, f)))
    assert isinstance(fn.parameters, tuple)
    [cls] = fn.parameters
    assert isinstance(cls.t, m.Type)
    actual = check.issubtype(r, m.GetAttr(cls.t, attr), fn.returns)
    assert (actual is None) == expected, repr(actual)


class ConcreteCall:
    def __call__(self, x: int) -> str: ...  # type: ignore[empty-body]


class ConcreteTag:
    tag: ClassVar[str] = ""


class ProtocolCallUnbound(Protocol):
    def __call__(self, f: Callable[[int], str], x: int, /) -> str: ...


type AliasSub = TypeSub
type AliasInit = ConcreteInit
type AliasIntOrStr = int | str
type AliasTag = ConcreteInit | ConcreteTag
type AliasAny = Any

# result: b = cast(a, None)
# `type[...]` of a callable is covariant, the same as of a class. A class with a `__call__` is a callable
_type_allowed_1: type[Callable[[int], object]] = cast(type[Callable[[int], str]], None)
_type_allowed_2: type[Callable[[int], str]] = cast(type[Callable[[int], object]], None)  # type: ignore[assignment]
_type_allowed_3: type[Callable[[int], str]] = cast(type[ConcreteCall], None)
_type_allowed_4: type[Callable[[int], str]] = cast(type[ConcreteF], None)  # type: ignore[assignment]
_type_allowed_5: type[ConcreteCall] = cast(type[Callable[[int], str]], None)  # type: ignore[assignment]
_type_allowed_6: type = cast(type[Callable[[int], str]], None)
_type_allowed_7: type[Callable[[int], str]] = cast(type, None)
_type_allowed_8: object = cast(type[Callable[[int], str]], None)
# It is still a class object, which a callable is not
_type_allowed_9: type[Callable[[int], str]] = cast(Callable[[int], str], None)  # type: ignore[assignment]
# A union in it is flipped
_type_allowed_10: type[Callable[[int], str] | ConcreteF] = cast(type[Callable[[int], str]], None)
_type_allowed_11: type[Callable[[int], str]] = cast(type[Callable[[int], str] | ConcreteF], None)  # type: ignore[assignment]
# How a callable is constructed is not known, so its class object cannot be called
_type_allowed_12: Callable[[int], str] = cast(type[Callable[[int], str]], None)  # type: ignore[assignment]
# It conforms to a protocol with what can be read from it, see DISAGREE_TYPE_CALLABLE below
_type_allowed_13: ProtocolX = cast(type[Callable[[int], str]], None)  # type: ignore[assignment]
_type_allowed_14: ProtocolCallUnbound = cast(type[Callable[[int], str]], None)  # type: ignore[assignment]
# `type[...]` of an alias is `type[...]` of what it is an alias of
_type_allowed_15: type[TypeBase] = cast(type[AliasSub], None)
_type_allowed_16: type[AliasSub] = cast(type[TypeBase], None)  # type: ignore[assignment]
_type_allowed_17: type[AliasSub] = cast(type[TypeSubSub], None)
_type_allowed_18: type = cast(type[AliasSub], None)
_type_allowed_19: type[AliasSub] = cast(type, None)
_type_allowed_20: object = cast(type[AliasSub], None)
_type_allowed_21: type[AliasSub] = cast(TypeSub, None)  # type: ignore[assignment]
_type_allowed_22: TypeSub = cast(type[AliasSub], None)  # type: ignore[assignment]
# Which is what calling it constructs, and what it conforms to a protocol with
_type_allowed_23: Callable[[int], ConcreteInit] = cast(type[AliasInit], None)
_type_allowed_24: ProtocolMake = cast(type[AliasInit], None)
_type_allowed_25: ProtocolX = cast(type[AliasInit], None)  # type: ignore[assignment]
# A union that it is an alias of is flipped
_type_allowed_26: type[AliasIntOrStr] = cast(type[int], None)
_type_allowed_27: type[int] = cast(type[AliasIntOrStr], None)  # type: ignore[assignment]
_type_allowed_28: type[int | str] = cast(type[AliasIntOrStr], None)
_type_allowed_29: type[AliasIntOrStr] = cast(type[int | str], None)
_type_allowed_30: list[type[AliasIntOrStr]] = cast(list[type[int | str]], None)
_type_allowed_31: list[type[AliasIntOrStr]] = cast(list[type[int]], None)  # type: ignore[assignment]
# `type[...]` of an alias of `Any` is `type[Any]`
_type_allowed_32: type[AliasAny] = cast(type[int], None)
_type_allowed_33: type[int] = cast(type[AliasAny], None)
_type_allowed_34: Callable[[int], str] = cast(type[AliasAny], None)
# See FUTURE_TYPE_TYPE below
_type_allowed_35: type = cast(type[type], None)

DISAGREE_TYPE_CALLABLE = pytest.mark.xfail(
    reason="DISAGREE: mypy only reads from `type` for `type[Callable[...]]`, so its `__call__` can be called with "
    "anything and it never conforms to a protocol. We read the `__call__` of the callable from it, which is not bound, "
    "the same as for the class object of a protocol",
)
FUTURE_TYPE_TYPE = pytest.mark.xfail(
    raises=NotImplementedError,
    reason="FUTURE: `type[type]`, the class object of a metaclass",
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[Callable[[int], str]], type[Callable[[int], object]], True),
        (type[Callable[[int], object]], type[Callable[[int], str]], False),
        (type[ConcreteCall], type[Callable[[int], str]], True),
        (type[ConcreteF], type[Callable[[int], str]], False),
        (type[Callable[[int], str]], type[ConcreteCall], False),
        (type[Callable[[int], str]], type, True),
        (type, type[Callable[[int], str]], True),
        (type[Callable[[int], str]], object, True),
        (Callable[[int], str], type[Callable[[int], str]], False),
        (type[Callable[[int], str]], type[Callable[[int], str] | ConcreteF], True),
        (type[Callable[[int], str] | ConcreteF], type[Callable[[int], str]], False),
        (type[Callable[[int], str]], Callable[[int], str], False),
        (type[Callable[[int], str]], ProtocolX, False),
        pytest.param(type[Callable[[int], str]], ProtocolCallUnbound, False, marks=DISAGREE_TYPE_CALLABLE),
        (type[AliasSub], type[TypeBase], True),
        (type[TypeBase], type[AliasSub], False),
        (type[TypeSubSub], type[AliasSub], True),
        (type[AliasSub], type, True),
        (type, type[AliasSub], True),
        (type[AliasSub], object, True),
        (TypeSub, type[AliasSub], False),
        (type[AliasSub], TypeSub, False),
        (type[AliasInit], Callable[[int], ConcreteInit], True),
        (type[AliasInit], ProtocolMake, True),
        (type[AliasInit], ProtocolX, False),
        (type[int], type[AliasIntOrStr], True),
        (type[AliasIntOrStr], type[int], False),
        (type[AliasIntOrStr], type[int | str], True),
        (type[int | str], type[AliasIntOrStr], True),
        (list[type[int | str]], list[type[AliasIntOrStr]], True),
        (list[type[int]], list[type[AliasIntOrStr]], False),
        (type[int], type[AliasAny], True),
        (type[AliasAny], type[int], True),
        (type[AliasAny], Callable[[int], str], True),
        pytest.param(type[type], type, True, marks=FUTURE_TYPE_TYPE),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_allowed_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: return cls.attr
# What is read from `type[...]` of an alias is read from the class object of what it is an alias of
def _type_allowed_attr_1(cls: type[AliasInit]) -> int:
    return cls.tag


def _type_allowed_attr_2(cls: type[AliasInit]) -> str:
    return cls.tag  # type: ignore[return-value]


def _type_allowed_attr_3(cls: type[AliasInit]) -> Callable[[], ConcreteInit]:
    return cls.make


def _type_allowed_attr_4(cls: type[AliasInit]) -> Callable[[ConcreteInit], ConcreteInit]:
    return cls.clone


# From each of them, when that is a union
def _type_allowed_attr_5(cls: type[AliasTag]) -> int | str:
    return cls.tag


def _type_allowed_attr_6(cls: type[AliasTag]) -> int:
    return cls.tag  # type: ignore[return-value]


def _type_allowed_attr_7(cls: type[AliasTag]) -> object:
    return cls.make  # type: ignore[union-attr]


# The `__call__` of a callable is not bound when it is read from its class object, the same as any other method
def _type_allowed_attr_8(cls: type[Callable[[int], str]]) -> Callable[[Callable[[int], str], int], str]:
    return cls.__call__


# See DISAGREE_TYPE_CALLABLE above
def _type_allowed_attr_9(cls: type[Callable[[int], str]]) -> Callable[[int], str]:
    return cls.__call__


@pytest.mark.parametrize(
    "f, attr, expected",
    [
        (_type_allowed_attr_1, "tag", True),
        (_type_allowed_attr_2, "tag", False),
        (_type_allowed_attr_3, "make", True),
        (_type_allowed_attr_4, "clone", True),
        (_type_allowed_attr_5, "tag", True),
        (_type_allowed_attr_6, "tag", False),
        (_type_allowed_attr_7, "make", False),
        (_type_allowed_attr_8, "__call__", True),
        pytest.param(_type_allowed_attr_9, "__call__", True, marks=DISAGREE_TYPE_CALLABLE),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_allowed_attributes(f: types.FunctionType, attr: str, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    fn = r.get(runtime.assert_name_fn(runtime.convert_and_add(r, s, f)))
    assert isinstance(fn.parameters, tuple)
    [cls] = fn.parameters
    actual = check.issubtype(r, m.GetAttr(cls.t, attr), fn.returns)
    assert (actual is None) == expected, repr(actual)


def test_type_allowed() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    int_, str_ = m.ClassName("builtins->int"), m.ClassName("builtins->str")
    tuple_ = m.Tuple((int_, str_))
    callable_ = m.Callable(
        parameters=(m.Parameter(kind=m.ParameterKind.POSITIONAL_ONLY, name=None, t=int_),),
        returns=str_,
    )
    alias = m.TypeAlias("tests.check.test_type->AliasIntOrStr")
    assert runtime.convert_and_add(r, s, type[tuple[int, str]]) == m.Type(tuple_)
    assert runtime.convert_and_add(r, s, type[Callable[[int], str]]) == m.Type(callable_)
    # An alias is not looked up, so a union that it is an alias of is not flipped
    assert runtime.convert_and_add(r, s, type[AliasIntOrStr]) == m.Type(alias)
    assert runtime.convert_and_add(r, s, type[tuple[int, str] | Callable[[int], str] | Any]) == m.Union.make(
        m.Type(tuple_), m.Type(callable_), m.TypeAny()
    )
    # Nothing else can be in a `type[...]`
    for bad in (type[Literal[1]], type[int | Literal[1]], type[type[int]]):
        out = runtime.convert_and_add(r, s, bad)
        assert isinstance(out, m.Error) or isinstance(out, m.Union)


def test_type_callable() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    callable_ = runtime.convert_and_add(r, s, Callable[[int], str])
    cls = runtime.convert_and_add(r, s, type[Callable[[int], str]])
    assert isinstance(callable_, m.Callable) and isinstance(callable_.parameters, tuple) and isinstance(cls, m.Type)
    assert concrete.as_callable(r, cls) is None
    assert concrete.concrete(r, cls).attributes["__call__"] == concrete.ConcreteField(
        m.Callable(
            parameters=(
                m.Parameter(kind=m.ParameterKind.POSITIONAL_ONLY, name=None, t=callable_),
                *callable_.parameters,
            ),
            returns=callable_.returns,
        ),
        readonly=True,
        unbound=True,
    )
    # There is nothing to bind when it can be called with anything
    cls_any = runtime.convert_and_add(r, s, type[Callable[..., str]])
    assert isinstance(cls_any, m.Type)
    assert concrete.concrete(r, cls_any).attributes["__call__"].t == cls_any.t


def test_type_alias() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.NoneType)
    init, alias_init = runtime.convert_and_add(r, s, type[ConcreteInit]), runtime.convert_and_add(r, s, type[AliasInit])
    assert isinstance(init, m.Type) and isinstance(alias_init, m.Type)
    assert concrete.concrete(r, alias_init) == concrete.concrete(r, init)
    assert concrete.as_callable(r, alias_init) == concrete.as_callable(r, init)
    # `type[...]` of an alias of `Any` can be called with anything, the same as `type[Any]`
    assert concrete.as_callable(r, runtime.convert_and_add(r, s, type[AliasAny])) == concrete.as_callable(
        r, m.TypeAny()
    )
    # FUTURE: `concrete` is of one class, so `_issubtype` and `get_attr` get to each one of a union before it
    alias_tag = runtime.convert_and_add(r, s, type[AliasTag])
    assert isinstance(alias_tag, m.Type)
    with pytest.raises(NotImplementedError):
        concrete.concrete(r, alias_tag)
    # Nothing else can be in a `type[...]`, which is only known once the alias is looked up
    r.add(m.TypeAlias("tests->AliasLiteral"), m.Literal.make(1))
    assert isinstance(check.issubtype(r, m.Type(m.TypeAlias("tests->AliasLiteral")), m.TypeAny()), m.NotIsSubType)


def test_type_alias_recursive() -> None:
    # mypy crashes on an alias that mentions itself inside of `type[...]`, so this has none of its tests
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    int_, str_, none = m.ClassName("builtins->int"), m.ClassName("builtins->str"), m.ClassName("builtins->NoneType")
    linked, linked_other = m.TypeAlias("tests->Linked"), m.TypeAlias("tests->LinkedOther")
    for alias in (linked, linked_other):  # type Linked = tuple[int, type[Linked] | None]
        r.add(alias, m.Tuple((int_, m.Union.make(m.Type(alias), none))))
    assert check.issubtype(r, m.Type(linked), m.Type(linked_other)) is None
    assert check.issubtype(r, m.Type(m.Tuple((int_, none))), m.Type(linked)) is None
    assert check.issubtype(r, m.Type(m.Tuple((int_, m.Type(m.Tuple((int_, none)))))), m.Type(linked)) is None
    assert check.issubtype(r, m.Type(m.Tuple((str_, none))), m.Type(linked)) is not None
    assert check.issubtype(r, m.Type(m.Tuple((int_, m.Tuple((int_, none))))), m.Type(linked)) is not None
