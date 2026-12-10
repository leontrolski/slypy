"""An overloaded function is all of its overloads at once, any one of which it can be called as.

So it is a subtype of whatever any one of its overloads is a subtype of. For something to be a subtype of it, that
has to be a subtype of every one of its overloads, each of which is its own comparison: a generic function can be
specialized differently for each one.

The implementation that is behind the overloads cannot be seen by whatever calls it, and a protocol has none. Whether
the overloads are valid in the first place (which is where the implementation comes in) is `test_overloads_valid`.
"""

from __future__ import annotations
from typing import Any, Callable, Protocol, Self, cast, overload

import pytest
from slypy import constants, errors, metatypes as m, runtime
from slypy.check import concrete, specialize, variance
from slypy.check.subtype import get_attr
from slypy.typeshed import builtins
from tests import helpers


@overload
def int_or_str(x: int) -> int: ...
@overload
def int_or_str(x: str) -> str: ...
def int_or_str(x: int | str) -> int | str:
    return x


def plain_int(x: int) -> int:
    return x


def plain_union(x: int | str) -> int | str:
    return x


def plain_object(x: object) -> int:
    return 1


def identity[T](x: T) -> T:
    return x


def first[T](x: list[T]) -> T:
    return x[0]


@overload
def first_or_int[T](x: list[T]) -> T: ...
@overload
def first_or_int(x: int) -> int: ...
def first_or_int(x: Any) -> Any:
    return x


def apply[T](f: Callable[[int], T]) -> T:
    return f(1)


def apply_list[T](f: Callable[[int], T]) -> list[T]:
    return [f(1)]


class ProtocolInt(Protocol):
    def __call__(self, x: int) -> int: ...


class ProtocolIntOrStr(Protocol):
    @overload
    def __call__(self, x: int) -> int: ...
    @overload
    def __call__(self, x: str) -> str: ...


class ProtocolStrOrInt(Protocol):
    @overload
    def __call__(self, x: str) -> str: ...
    @overload
    def __call__(self, x: int) -> int: ...


class ProtocolIntOrStrOrBytes(Protocol):
    @overload
    def __call__(self, x: int) -> int: ...
    @overload
    def __call__(self, x: str) -> str: ...
    @overload
    def __call__(self, x: bytes) -> bytes: ...


class ProtocolWide(Protocol):
    @overload
    def __call__(self, x: int) -> object: ...
    @overload
    def __call__(self, x: str) -> object: ...


class ProtocolBool(Protocol):
    @overload
    def __call__(self, x: bool) -> int: ...
    @overload
    def __call__(self, x: str) -> str: ...


class ProtocolListOrInt(Protocol):
    @overload
    def __call__(self, x: list[int]) -> list[int]: ...
    @overload
    def __call__(self, x: int) -> int: ...


class ProtocolFirstOrInt(Protocol):
    @overload
    def __call__[T](self, x: list[T]) -> T: ...
    @overload
    def __call__(self, x: int) -> int: ...


# result: b = a
# An overloaded function can be called as any one of its overloads
_overload_1: Callable[[int], int] = int_or_str
_overload_2: Callable[[str], str] = int_or_str
_overload_3: Callable[[bool], int] = int_or_str
_overload_4: Callable[[int], object] = int_or_str
_overload_5: ProtocolInt = int_or_str
_overload_6: object = int_or_str
# And only as one of them: not as some of one and some of another
_overload_7: Callable[[int], str] = int_or_str  # type: ignore[assignment]
_overload_8: Callable[[bytes], bytes] = int_or_str  # type: ignore[assignment]
_overload_9: Callable[[int | str], int | str] = int_or_str  # type: ignore[assignment]
# `Any` is whatever each overload takes
_overload_10: Callable[..., Any] = int_or_str
_overload_11: Callable[..., int] = int_or_str
_overload_12: Callable[..., bytes] = int_or_str  # type: ignore[assignment]
_overload_13: Callable[[Any], int] = int_or_str
_overload_14: Callable[[Any], str] = int_or_str
_overload_15: Callable[[Any], bytes] = int_or_str  # type: ignore[assignment]
# What is overloaded has to be called as every one of its overloads
_overload_16: ProtocolIntOrStr = int_or_str
_overload_17: ProtocolWide = int_or_str
_overload_18: ProtocolBool = int_or_str
_overload_19: ProtocolIntOrStrOrBytes = int_or_str  # type: ignore[assignment]
_overload_20: ProtocolIntOrStr = cast(ProtocolIntOrStrOrBytes, None)
_overload_21: ProtocolIntOrStrOrBytes = cast(ProtocolIntOrStr, None)  # type: ignore[assignment]
_overload_22: ProtocolIntOrStr = cast(Callable[..., Any], None)
# Which a function without overloads can also be
_overload_23: ProtocolWide = plain_union
_overload_24: ProtocolWide = plain_object
_overload_25: ProtocolIntOrStr = plain_int  # type: ignore[assignment]
_overload_26: ProtocolIntOrStr = plain_union  # type: ignore[assignment]
# See the DISAGREE below
_overload_27: ProtocolStrOrInt = int_or_str  # type: ignore[assignment]
_overload_28: ProtocolStrOrInt = cast(ProtocolIntOrStr, None)  # type: ignore[assignment]

DISAGREE_ORDER = pytest.mark.xfail(
    reason="DISAGREE: mypy has the overloads be in the same order as the ones that they are compared to. "
    "We don't, as whatever can be called as each of them can be called as all of them, so these are `True`",
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (int_or_str, Callable[[int], int], True),
        (int_or_str, Callable[[str], str], True),
        (int_or_str, Callable[[bool], int], True),
        (int_or_str, Callable[[int], object], True),
        (int_or_str, ProtocolInt, True),
        (int_or_str, object, True),
        (int_or_str, Callable[[int], str], False),
        (int_or_str, Callable[[bytes], bytes], False),
        (int_or_str, Callable[[int | str], int | str], False),
        (int_or_str, Callable[..., Any], True),
        (int_or_str, Callable[..., int], True),
        (int_or_str, Callable[..., bytes], False),
        (int_or_str, Callable[[Any], int], True),
        (int_or_str, Callable[[Any], str], True),
        (int_or_str, Callable[[Any], bytes], False),
        (int_or_str, ProtocolIntOrStr, True),
        (int_or_str, ProtocolWide, True),
        (int_or_str, ProtocolBool, True),
        (int_or_str, ProtocolIntOrStrOrBytes, False),
        (ProtocolIntOrStrOrBytes, ProtocolIntOrStr, True),
        (ProtocolIntOrStr, ProtocolIntOrStrOrBytes, False),
        (Callable[..., Any], ProtocolIntOrStr, True),
        (plain_union, ProtocolWide, True),
        (plain_object, ProtocolWide, True),
        (plain_int, ProtocolIntOrStr, False),
        (plain_union, ProtocolIntOrStr, False),
        pytest.param(int_or_str, ProtocolStrOrInt, False, marks=DISAGREE_ORDER),
        pytest.param(ProtocolIntOrStr, ProtocolStrOrInt, False, marks=DISAGREE_ORDER),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_overloads(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_issubtype_overloads_because() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    function = "def int_or_str(x: builtins->int) -> builtins->int, def int_or_str(x: builtins->str) -> builtins->str"
    assert repr(helpers.issubtype(r, s, int_or_str, Callable[[int], str])) == (
        f"no overload of Overload[{function}] is a subtype of Callable[[builtins->int], builtins->str] because:\n"
        "  overload - def int_or_str(x: builtins->int) -> builtins->int: return type mismatch because:\n"
        "    builtins->int is not a subtype of builtins->str because:\n"
        "      builtins->object is not a subtype of builtins->str\n"
        "  overload - def int_or_str(x: builtins->str) -> builtins->str: parameter type mismatches because:\n"
        "    builtins->int is not a subtype of builtins->str because:\n"
        "      builtins->object is not a subtype of builtins->str"
    )
    call = "ProtocolIntOrStr.__call__"
    assert repr(helpers.issubtype(r, s, plain_int, ProtocolIntOrStr)) == (
        "tests.check.test_overloads->plain_int does not conform to protocol "
        "tests.check.test_overloads->ProtocolIntOrStr because:\n"
        "  attribute __call__: def plain_int(x: builtins->int) -> builtins->int is not a subtype of every overload of "
        f"Overload[def {call}(x: builtins->int) -> builtins->int, def {call}(x: builtins->str) -> builtins->str] "
        "because:\n"
        "    overload - def ProtocolIntOrStr.__call__(x: builtins->str) -> builtins->str: return type mismatch because:\n"
        "      builtins->int is not a subtype of builtins->str because:\n"
        "        builtins->object is not a subtype of builtins->str"
    )


# result: b = a
# A generic function is specialized for each of the overloads that it has to be called as
_overload_generic_1: ProtocolIntOrStr = identity
_overload_generic_2: ProtocolListOrInt = identity
_overload_generic_3: ProtocolListOrInt = first  # type: ignore[assignment]
# And each overload has type vars of its own
_overload_generic_4: Callable[[list[int]], int] = first_or_int
_overload_generic_5: Callable[[list[str]], str] = first_or_int
_overload_generic_6: Callable[[int], int] = first_or_int
_overload_generic_7: Callable[[list[str]], int] = first_or_int  # type: ignore[assignment]
_overload_generic_8: ProtocolListOrInt = first_or_int  # type: ignore[assignment]
_overload_generic_9: Callable[[list[int]], int] = cast(ProtocolFirstOrInt, None)
# Which whatever is called as it has to be generic in
_overload_generic_10: ProtocolFirstOrInt = first_or_int
_overload_generic_11: ProtocolFirstOrInt = identity  # type: ignore[assignment]
_overload_generic_12: ProtocolFirstOrInt = first  # type: ignore[assignment]
_overload_generic_13: ProtocolFirstOrInt = cast(ProtocolListOrInt, None)  # type: ignore[assignment]
# An overload that cannot be called says nothing of the type vars that are being solved for
_overload_generic_14: Callable[[ProtocolIntOrStr], int] = apply
_overload_generic_15: Callable[[ProtocolStrOrInt], int] = apply
_overload_generic_16: Callable[[ProtocolStrOrInt], str] = apply  # type: ignore[assignment]
_overload_generic_17: Callable[[ProtocolStrOrInt], list[int]] = apply_list


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (identity, ProtocolIntOrStr, True),
        (identity, ProtocolListOrInt, True),
        (first, ProtocolListOrInt, False),
        (first_or_int, Callable[[list[int]], int], True),
        (first_or_int, Callable[[list[str]], str], True),
        (first_or_int, Callable[[int], int], True),
        (first_or_int, Callable[[list[str]], int], False),
        (first_or_int, ProtocolListOrInt, False),
        (ProtocolFirstOrInt, Callable[[list[int]], int], True),
        (first_or_int, ProtocolFirstOrInt, True),
        (identity, ProtocolFirstOrInt, False),
        (first, ProtocolFirstOrInt, False),
        (ProtocolListOrInt, ProtocolFirstOrInt, False),
        (apply, Callable[[ProtocolIntOrStr], int], True),
        (apply, Callable[[ProtocolStrOrInt], int], True),
        (apply, Callable[[ProtocolStrOrInt], str], False),
        (apply_list, Callable[[ProtocolStrOrInt], list[int]], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_overloads_generic(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_overloads_specialized() -> None:
    r, s = helpers.registry(builtins.int, builtins.list)
    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, first_or_int))
    first_or_int_int = m.Specialized(name, m.Tuple.make((m.ClassName("builtins->int"),)))  # `first_or_int[int]`
    # FUTURE: each overload has type vars of its own, which are not the ones that the function is specialized with
    with pytest.raises(NotImplementedError):
        specialize.specialize(r, first_or_int_int)


class Methods:
    @overload
    def method(self, x: int) -> int: ...
    @overload
    def method(self, x: str) -> str: ...
    def method(self, x: int | str) -> int | str:
        return x

    @overload
    @classmethod
    def class_method(cls, x: int) -> int: ...
    @overload
    @classmethod
    def class_method(cls, x: str) -> str: ...
    @classmethod
    def class_method(cls, x: int | str) -> int | str:
        return x

    @overload
    @staticmethod
    def static_method() -> int: ...
    @overload
    @staticmethod
    def static_method(x: str) -> str: ...
    @staticmethod
    def static_method(x: str | None = None) -> int | str:
        return 1 if x is None else x

    @overload
    def chain(self, x: int) -> Self: ...
    @overload
    def chain(self, x: str) -> str: ...
    def chain(self, x: int | str) -> Self | str:
        return self


class MethodsSub(Methods): ...


class Box[T]:
    @overload
    def total(self: Box[int]) -> int: ...
    @overload
    def total(self: Box[str]) -> str: ...
    def total(self) -> int | str:
        return 1

    @overload
    def get(self, default: None = None) -> T | None: ...
    @overload
    def get(self, default: T) -> T: ...
    def get(self, default: T | None = None) -> T | None:
        return default


# result: b = a
# Each overload of a method is bound to what the method is read from
_overload_method_1: Callable[[int], int] = Methods().method
_overload_method_2: Callable[[str], str] = Methods().method
_overload_method_3: Callable[[int], str] = Methods().method  # type: ignore[assignment]
_overload_method_4: Callable[[int], int] = MethodsSub().method
# Or not, when it is read from the class
_overload_method_5: Callable[[Methods, int], int] = Methods.method
_overload_method_6: Callable[[Methods, str], str] = Methods.method
_overload_method_7: Callable[[MethodsSub, str], str] = Methods.method
_overload_method_8: Callable[[int], int] = Methods.method  # type: ignore[assignment]
# Whichever kind of method it is
_overload_method_9: Callable[[int], int] = Methods().class_method
_overload_method_10: Callable[[str], str] = Methods.class_method
_overload_method_11: Callable[[Methods, int], int] = Methods.class_method  # type: ignore[assignment]
_overload_method_12: Callable[[], int] = Methods().static_method
_overload_method_13: Callable[[str], str] = Methods.static_method
_overload_method_14: Callable[[int], str] = Methods.static_method  # type: ignore[assignment]
# `Self` is what each of them is read from
_overload_method_15: Callable[[int], Methods] = Methods().chain
_overload_method_16: Callable[[int], MethodsSub] = MethodsSub().chain
_overload_method_17: Callable[[str], str] = MethodsSub().chain
_overload_method_18: Callable[[int], MethodsSub] = Methods().chain  # type: ignore[assignment]
_overload_method_19: Callable[[MethodsSub, int], MethodsSub] = Methods.chain
_overload_method_20: Callable[[Methods, int], MethodsSub] = Methods.chain  # type: ignore[assignment]
# What is read is still overloaded
_overload_method_21: ProtocolIntOrStr = Methods().method
_overload_method_22: ProtocolIntOrStrOrBytes = Methods().method  # type: ignore[assignment]
# An overload can only be read from what its `self` is annotated with, which leaves the ones that can be
_overload_method_23: Callable[[], int] = Box[int]().total
_overload_method_24: Callable[[], str] = Box[str]().total
_overload_method_25: Callable[[], int] = Box[str]().total  # type: ignore[assignment]
_overload_method_26: Callable[[], object] = Box[bytes]().total  # type: ignore[misc]
# The type vars of the class are specialized in each of them
_overload_method_27: Callable[[], int | None] = Box[int]().get
_overload_method_28: Callable[[None], int | None] = Box[int]().get
_overload_method_29: Callable[[int], int] = Box[int]().get
_overload_method_30: Callable[[], int] = Box[int]().get  # type: ignore[assignment]
_overload_method_31: Callable[[str], str] = Box[int]().get  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (Methods, "method", Callable[[int], int], True),
        (Methods, "method", Callable[[str], str], True),
        (Methods, "method", Callable[[int], str], False),
        (MethodsSub, "method", Callable[[int], int], True),
        (type[Methods], "method", Callable[[Methods, int], int], True),
        (type[Methods], "method", Callable[[Methods, str], str], True),
        (type[Methods], "method", Callable[[MethodsSub, str], str], True),
        (type[Methods], "method", Callable[[int], int], False),
        (Methods, "class_method", Callable[[int], int], True),
        (type[Methods], "class_method", Callable[[str], str], True),
        (type[Methods], "class_method", Callable[[Methods, int], int], False),
        (Methods, "static_method", Callable[[], int], True),
        (type[Methods], "static_method", Callable[[str], str], True),
        (type[Methods], "static_method", Callable[[int], str], False),
        (Methods, "chain", Callable[[int], Methods], True),
        (MethodsSub, "chain", Callable[[int], MethodsSub], True),
        (MethodsSub, "chain", Callable[[str], str], True),
        (Methods, "chain", Callable[[int], MethodsSub], False),
        (type[Methods], "chain", Callable[[MethodsSub, int], MethodsSub], True),
        (type[Methods], "chain", Callable[[Methods, int], MethodsSub], False),
        (Methods, "method", ProtocolIntOrStr, True),
        (Methods, "method", ProtocolIntOrStrOrBytes, False),
        (Box[int], "total", Callable[[], int], True),
        (Box[str], "total", Callable[[], str], True),
        (Box[str], "total", Callable[[], int], False),
        (Box[bytes], "total", Callable[[], object], False),
        (Box[int], "get", Callable[[], int | None], True),
        (Box[int], "get", Callable[[None], int | None], True),
        (Box[int], "get", Callable[[int], int], True),
        (Box[int], "get", Callable[[], int], False),
        (Box[int], "get", Callable[[str], str], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_overloads_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


def test_bound_overloads() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    int_name, str_name = m.ClassName("builtins->int"), m.ClassName("builtins->str")
    name = m.FnName("tests.check.test_overloads->Box.total")
    box_int = runtime.convert_and_add(r, s, Box[int])
    box_bytes = runtime.convert_and_add(r, s, Box[bytes])

    # Reading it keeps the overloads that can be bound, and binds the implementation that is behind them
    assert get_attr(r, m.GetAttr(box_int, "total")) == m.Callable(
        name=name,
        parameters=m.Params(),
        returns=m.Union.make(int_name, str_name),
        overloads=(m.Callable(name=name, parameters=m.Params(), returns=int_name),),
    )
    # Without any that can be, it is not there
    assert get_attr(r, m.GetAttr(box_bytes, "total")) == m.Unknown()


class ProtocolMethod(Protocol):
    @overload
    def method(self, x: int) -> int: ...
    @overload
    def method(self, x: str) -> str: ...


class ProtocolMethodInt(Protocol):
    def method(self, x: int) -> int: ...


class ProtocolMethodBytes(Protocol):
    @overload
    def method(self, x: int) -> int: ...
    @overload
    def method(self, x: bytes) -> bytes: ...


class ProtocolClassMethod(Protocol):
    @overload
    @classmethod
    def class_method(cls, x: int) -> int: ...
    @overload
    @classmethod
    def class_method(cls, x: str) -> str: ...


class ProtocolClassMethodInner(Protocol):
    @classmethod
    @overload
    def class_method(cls, x: int) -> int: ...
    @classmethod
    @overload
    def class_method(cls, x: str) -> str: ...


class ProtocolStaticMethod(Protocol):
    @overload
    @staticmethod
    def static_method() -> int: ...
    @overload
    @staticmethod
    def static_method(x: str) -> str: ...


class ConcreteMethodUnion:
    def method(self, x: int | str) -> int | str:
        return x


class ConcreteMethodInt:
    def method(self, x: int) -> int:
        return x


class ConcreteMethodAny:
    def method(self, x: Any) -> Any:
        return x


# result: b = a
# A method conforms to an overloaded one of a protocol when it can be called as every one of the overloads
_overload_protocol_1: ProtocolMethod = cast(Methods, None)
_overload_protocol_2: ProtocolMethod = cast(MethodsSub, None)
_overload_protocol_3: ProtocolMethod = cast(ConcreteMethodAny, None)
_overload_protocol_4: ProtocolMethod = cast(ConcreteMethodUnion, None)  # type: ignore[assignment]
_overload_protocol_5: ProtocolMethod = cast(ConcreteMethodInt, None)  # type: ignore[assignment]
_overload_protocol_6: ProtocolMethodBytes = cast(Methods, None)  # type: ignore[assignment]
_overload_protocol_7: ProtocolMethod = cast(ProtocolMethodBytes, None)  # type: ignore[assignment]
# And an overloaded method conforms to one that is not when any one of its overloads does
_overload_protocol_8: ProtocolMethodInt = cast(Methods, None)
_overload_protocol_9: ProtocolMethodInt = cast(ProtocolMethod, None)
_overload_protocol_10: ProtocolMethodInt = cast(ProtocolMethodBytes, None)
_overload_protocol_11: ProtocolMethod = cast(ProtocolMethodInt, None)  # type: ignore[assignment]
# Whichever kind of method it is, and whichever way around it is decorated
_overload_protocol_12: ProtocolClassMethod = cast(Methods, None)
_overload_protocol_13: ProtocolClassMethodInner = cast(Methods, None)
_overload_protocol_14: ProtocolStaticMethod = cast(Methods, None)
_overload_protocol_15: type[ProtocolClassMethod] = Methods
_overload_protocol_16: ProtocolClassMethod = cast(ConcreteMethodAny, None)  # type: ignore[assignment]
# An overloaded method is not an overloaded `__call__`
_overload_protocol_17: ProtocolIntOrStr = cast(Methods, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Methods, ProtocolMethod, True),
        (MethodsSub, ProtocolMethod, True),
        (ConcreteMethodAny, ProtocolMethod, True),
        (ConcreteMethodUnion, ProtocolMethod, False),
        (ConcreteMethodInt, ProtocolMethod, False),
        (Methods, ProtocolMethodBytes, False),
        (ProtocolMethodBytes, ProtocolMethod, False),
        (Methods, ProtocolMethodInt, True),
        (ProtocolMethod, ProtocolMethodInt, True),
        (ProtocolMethodBytes, ProtocolMethodInt, True),
        (ProtocolMethodInt, ProtocolMethod, False),
        (Methods, ProtocolClassMethod, True),
        (Methods, ProtocolClassMethodInner, True),
        (Methods, ProtocolStaticMethod, True),
        (type[Methods], type[ProtocolClassMethod], True),
        (ConcreteMethodAny, ProtocolClassMethod, False),
        (Methods, ProtocolIntOrStr, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_overloads_protocols(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class Init[T]:
    @overload
    def __init__(self: Init[int], x: int) -> None: ...
    @overload
    def __init__(self: Init[str], x: str) -> None: ...
    def __init__(self, x: Any) -> None: ...


class InitMixed[T]:
    @overload
    def __init__(self: InitMixed[int], x: int) -> None: ...
    @overload
    def __init__(self, x: list[T]) -> None: ...
    def __init__(self, x: Any) -> None: ...


class InitPlain:
    @overload
    def __init__(self, x: int) -> None: ...
    @overload
    def __init__(self, x: str, y: str) -> None: ...
    def __init__(self, x: Any, y: Any = None) -> None: ...


# result: b = a
# A class is called as each overload of its `__init__`
_overload_init_1: Callable[[int], InitPlain] = InitPlain
_overload_init_2: Callable[[str, str], InitPlain] = InitPlain
_overload_init_3: Callable[[str], InitPlain] = InitPlain  # type: ignore[assignment]
# Each of which constructs what its `self` is annotated with
_overload_init_4: Callable[[int], Init[int]] = Init
_overload_init_5: Callable[[str], Init[str]] = Init
_overload_init_6: Callable[[int], Init[str]] = Init  # type: ignore[assignment]
_overload_init_7: Callable[[str], Init[int]] = Init  # type: ignore[assignment]
_overload_init_8: Callable[[bytes], Init[int]] = Init  # type: ignore[assignment]
_overload_init_9: Callable[[int], InitMixed[int]] = InitMixed
_overload_init_10: Callable[[list[str]], InitMixed[str]] = InitMixed
_overload_init_11: Callable[[list[str]], InitMixed[int]] = InitMixed  # type: ignore[assignment]
_overload_init_12: Callable[[int], InitMixed[str]] = InitMixed  # type: ignore[assignment]
# A class that is specialized only has the overloads that construct it
_overload_init_13: Callable[[int], Init[int]] = Init[int]
_overload_init_14: Callable[[str], Init[int]] = Init[int]  # type: ignore[assignment]
_overload_init_15: Callable[[list[str]], InitMixed[str]] = InitMixed[str]
# See the DISAGREE below
_overload_init_16: Callable[[str], Init[str]] = Init[int]
_overload_init_17: Callable[[int], InitMixed[int]] = InitMixed[str]

DISAGREE_INIT = pytest.mark.xfail(
    reason="DISAGREE: mypy constructs what `self` is annotated with, whatever the class is specialized with. "
    "We cannot construct what `self` cannot be (like `ty`), so these are `False`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[InitPlain], Callable[[int], InitPlain], True),
        (type[InitPlain], Callable[[str, str], InitPlain], True),
        (type[InitPlain], Callable[[str], InitPlain], False),
        (type[Init], Callable[[int], Init[int]], True),
        (type[Init], Callable[[str], Init[str]], True),
        (type[Init], Callable[[int], Init[str]], False),
        (type[Init], Callable[[str], Init[int]], False),
        (type[Init], Callable[[bytes], Init[int]], False),
        (type[InitMixed], Callable[[int], InitMixed[int]], True),
        (type[InitMixed], Callable[[list[str]], InitMixed[str]], True),
        (type[InitMixed], Callable[[list[str]], InitMixed[int]], False),
        (type[InitMixed], Callable[[int], InitMixed[str]], False),
        (type[Init[int]], Callable[[int], Init[int]], True),
        (type[Init[int]], Callable[[str], Init[int]], False),
        (type[InitMixed[str]], Callable[[list[str]], InitMixed[str]], True),
        pytest.param(type[Init[int]], Callable[[str], Init[str]], True, marks=DISAGREE_INIT),
        pytest.param(type[InitMixed[str]], Callable[[int], InitMixed[int]], True, marks=DISAGREE_INIT),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_overloads_init(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_as_callable_overloads() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    init = "tests.check.test_overloads->Init"
    overload_int = f"def Init.__init__(x: builtins->int) -> {init}[builtins->int]"
    overload_str = f"def Init.__init__(x: builtins->str) -> {init}[builtins->str]"

    def overloads(t: object) -> list[str]:
        fn = concrete.as_callable(r, runtime.convert_and_add(r, s, t))
        assert fn is not None
        return [repr(overload) for overload in fn.overloads]

    # Each overload is bound to what it constructs
    assert overloads(type[Init]) == [overload_int, overload_str]
    # Which leaves the ones that construct what the class is specialized with
    assert overloads(type[Init[int]]) == [overload_int]
    assert overloads(type[Init[str]]) == [overload_str]


class Covariant[T]:
    @overload
    def get(self, x: int) -> T: ...
    @overload
    def get(self, x: str) -> tuple[T, ...]: ...
    def get(self, x: object) -> Any:
        return x


class Invariant[T]:
    @overload
    def get(self, x: int) -> T: ...
    @overload
    def get(self, x: tuple[T]) -> int: ...
    def get(self, x: object) -> Any:
        return x


class Implementation[T]:
    @overload
    def get(self, x: int) -> T: ...
    @overload
    def get(self, x: str) -> tuple[T, ...]: ...
    def get(self, x: int | str | list[T]) -> Any:
        return x


# result: b = a
# The variance of a type var is inferred from every overload that it is in
_overload_variance_1: Covariant[int | str] = cast(Covariant[int], None)
_overload_variance_2: Covariant[int] = cast(Covariant[int | str], None)  # type: ignore[assignment]
_overload_variance_3: Invariant[int | str] = cast(Invariant[int], None)  # type: ignore[assignment]
_overload_variance_4: Invariant[int] = cast(Invariant[int | str], None)  # type: ignore[assignment]
# And not from the implementation, which nothing can call
_overload_variance_5: Implementation[int | str] = cast(Implementation[int], None)
_overload_variance_6: Implementation[int] = cast(Implementation[int | str], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Covariant[int], Covariant[int | str], True),
        (Covariant[int | str], Covariant[int], False),
        (Invariant[int], Invariant[int | str], False),
        (Invariant[int | str], Invariant[int], False),
        (Implementation[int], Implementation[int | str], True),
        (Implementation[int | str], Implementation[int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_overloads_variance(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


@pytest.mark.parametrize(
    "t, expected",
    [
        (Covariant, m.Variance.COVARIANT),
        (Invariant, m.Variance.INVARIANT),
        (Implementation, m.Variance.COVARIANT),
    ],
    ids=helpers.id_repr,
)
def test_infer_variances_overloads(t: object, expected: m.Variance) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object)
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, t))
    assert variance.infer_variances(r, name) == (expected,)


@overload  # type: ignore[no-overload-impl]
def no_implementation(x: int) -> int: ...
@overload
def no_implementation(x: str) -> str: ...


def test_convert_overloads() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    int_name, str_name = m.ClassName("builtins->int"), m.ClassName("builtins->str")

    def overloads(name: m.FnName) -> tuple[m.Callable, ...]:
        return (
            m.Callable(name=name, parameters=m.Params(either=(m.Param("x", int_name),)), returns=int_name),
            m.Callable(name=name, parameters=m.Params(either=(m.Param("x", str_name),)), returns=str_name),
        )

    # Each overload is a function of its own, the rest is the implementation that is behind them
    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, int_or_str))
    assert name == m.FnName("tests.check.test_overloads->int_or_str")
    int_or_str_union = m.Union.make(int_name, str_name)
    assert r.get(name) == m.Callable(
        name=name,
        parameters=m.Params(either=(m.Param("x", int_or_str_union),)),
        returns=int_or_str_union,
        overloads=overloads(name),
    )
    # Without an implementation (as in a protocol), it is one that could be anything
    runtime.convert_and_add(r, s, ProtocolIntOrStr)
    name = m.FnName("tests.check.test_overloads->ProtocolIntOrStr.__call__")
    self_param = m.Param("self", m.Unknown())
    assert r.get(name) == m.Callable(
        name=name,
        parameters=constants.ANY_PARAMS,
        returns=constants.ANY,
        overloads=tuple(
            m.Callable(name=name, parameters=m.Params(either=(self_param, *fn.parameters.either)), returns=fn.returns)
            for fn in overloads(name)
            if isinstance(fn.parameters, m.Params)
        ),
    )


def test_convert_overloads_methods() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.NoneType)
    for cls in (Methods, ProtocolClassMethod, ProtocolClassMethodInner, ProtocolStaticMethod):
        runtime.convert_and_add(r, s, cls)

    # The kind of method is that of the implementation, or else of the overloads
    def kinds(cls: type[object]) -> dict[str, str]:
        name = runtime.get_name(cls)
        assert isinstance(name, m.ClassName | m.ProtocolName)
        return {field.name: field.t.kind for field in r.get(name).fields if isinstance(field.t, m.Method)}

    assert kinds(Methods) == {
        "method": "method",
        "class_method": "classmethod",
        "static_method": "staticmethod",
        "chain": "method",
    }
    assert kinds(ProtocolClassMethod) == {"class_method": "classmethod"}
    assert kinds(ProtocolClassMethodInner) == {"class_method": "classmethod"}
    assert kinds(ProtocolStaticMethod) == {"static_method": "staticmethod"}

    for name in ("Methods.class_method", "ProtocolClassMethod.class_method", "ProtocolClassMethodInner.class_method"):
        fn = r.get(m.FnName(f"tests.check.test_overloads->{name}"))
        assert [repr(overload) for overload in fn.overloads] == [
            f"def {name}(cls: Unknown, x: builtins->int) -> builtins->int",
            f"def {name}(cls: Unknown, x: builtins->str) -> builtins->str",
        ]
    for name in ("Methods.static_method", "ProtocolStaticMethod.static_method"):
        fn = r.get(m.FnName(f"tests.check.test_overloads->{name}"))
        assert [repr(overload) for overload in fn.overloads] == [
            f"def {name}() -> builtins->int",
            f"def {name}(x: builtins->str) -> builtins->str",
        ]


def test_convert_overloads_no_implementation() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    # Nothing is left of it at runtime, `typing` replaces every one of them with the same function
    with pytest.raises(errors.SlyPyError, match="Cannot add an overloaded function without an implementation"):
        runtime.convert_and_add(r, s, no_implementation)
