"""What can be called has five shapes, all of which are compared as what `concrete.as_callable` makes of them.

A `Callable`/`FnName`, a protocol with `__call__`, an instance of a class with `__call__`, a class object (see
`_make_init`) and `Callable[..., X]`, which is a `m.Callable` with `constants.ANY_PARAMS`.
"""

from __future__ import annotations
from typing import Any, Callable, Protocol, cast
from slypy import constants, metatypes as m, runtime

import pytest
from slypy.typeshed import builtins, types
from tests import helpers


class ProtocolEmpty(Protocol): ...


class ProtocolCall(Protocol):
    def __call__(self, x: int) -> int: ...


class ProtocolF(Protocol):
    def f(self) -> str: ...


class ProtocolCallAndF(Protocol):
    def __call__(self, x: int) -> int: ...
    def f(self) -> str: ...


class ProtocolCallAndAttr(Protocol):
    other: int

    def __call__(self, x: int) -> int: ...


class ProtocolCallAndName(Protocol):
    __name__: str

    def __call__(self, x: int) -> int: ...


class ProtocolNameInt(Protocol):
    __name__: int


class ProtocolHash(Protocol):
    def __hash__(self) -> int: ...


class ConcreteInit:
    def __init__(self, x: int) -> None: ...


class ConcreteEmpty: ...


class ConcreteCall:
    def __call__(self, x: int) -> int:
        return x


class ReturnsOf[T]:
    @property
    def f(self) -> Callable[..., T]: ...  # type: ignore[empty-body]


def int_to_int(x: int) -> int:
    return x


def identity[T](x: T) -> T:
    return x


# result: b = a
# A class object is called with its `__init__`, an instance of it is not
_callable_kind_1: Callable[[int], ConcreteInit] = ConcreteInit
_callable_kind_2: Callable[[], ConcreteEmpty] = ConcreteEmpty
_callable_kind_3: Callable[[str], ConcreteInit] = ConcreteInit  # type: ignore[assignment]
_callable_kind_4: Callable[[], ConcreteEmpty] = ConcreteEmpty()  # type: ignore[assignment]
# An instance is called with its `__call__`
_callable_kind_5: Callable[[int], int] = ConcreteCall()
_callable_kind_6: ProtocolCall = ConcreteCall()
_callable_kind_7: Callable[[str], int] = ConcreteCall()  # type: ignore[assignment]
# A function is more than its `__call__`, the rest of the protocol counts too
_callable_kind_8: ProtocolCall = int_to_int
_callable_kind_9: ProtocolEmpty = int_to_int
_callable_kind_10: ProtocolF = int_to_int  # type: ignore[assignment]
_callable_kind_11: ProtocolCallAndF = int_to_int  # type: ignore[assignment]
_callable_kind_12: ProtocolCallAndAttr = int_to_int  # type: ignore[assignment]
# `...` is compatible with any parameters, in both directions, whatever the other side is
_callable_kind_13: Callable[..., int] = int_to_int
_callable_kind_14: Callable[[int], int] = cast(Callable[..., int], None)
_callable_kind_15: Callable[..., str] = int_to_int  # type: ignore[assignment]
_callable_kind_16: Callable[..., int] = cast(Callable[..., int], None)
_callable_kind_17: Callable[..., str] = cast(Callable[..., int], None)  # type: ignore[assignment]
_callable_kind_18: Callable[..., int] = identity
_callable_kind_19: Callable[..., ConcreteInit] = ConcreteInit
_callable_kind_20: Callable[..., int] = ConcreteCall()
_callable_kind_21: Callable[..., int] = cast(ProtocolCall, None)
_callable_kind_22: ProtocolCall = cast(Callable[..., int], None)
_callable_kind_23: Callable[..., int] = ConcreteEmpty()  # type: ignore[assignment]
# and it has no parameters for a type var to be contravariant in
_callable_kind_24: ReturnsOf[int | str] = cast(ReturnsOf[int], None)
_callable_kind_25: ReturnsOf[int] = cast(ReturnsOf[int | str], None)  # type: ignore[assignment]
# A function and a `Callable` have the attributes of `types.FunctionType`, and so of `object`
_callable_kind_26: ProtocolCallAndName = int_to_int
_callable_kind_27: ProtocolCallAndName = cast(Callable[..., int], None)
_callable_kind_28: ProtocolCallAndName = cast(Callable[..., str], None)  # type: ignore[assignment]
_callable_kind_29: ProtocolNameInt = int_to_int  # type: ignore[assignment]
_callable_kind_30: ProtocolHash = int_to_int
# An instance with `__call__` does not
_callable_kind_31: ProtocolCallAndName = ConcreteCall()  # type: ignore[assignment]
# A bare `Callable` is `Callable[..., Any]`
_callable_kind_32: Callable = int_to_int  # type: ignore[type-arg]
_callable_kind_33: Callable[[int], int] = cast(Callable, None)  # type: ignore[type-arg]
_callable_kind_34: Callable[[int], str] = cast(Callable, None)  # type: ignore[type-arg]
_callable_kind_35: Callable[..., Any] = cast(Callable, None)  # type: ignore[type-arg]
_callable_kind_36: Callable = cast(Callable[..., Any], None)  # type: ignore[type-arg]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[ConcreteInit], Callable[[int], ConcreteInit], True),
        (type[ConcreteEmpty], Callable[[], ConcreteEmpty], True),
        (type[ConcreteInit], Callable[[str], ConcreteInit], False),
        (ConcreteEmpty, Callable[[], ConcreteEmpty], False),
        (ConcreteCall, Callable[[int], int], True),
        (ConcreteCall, ProtocolCall, True),
        (ConcreteCall, Callable[[str], int], False),
        (int_to_int, ProtocolCall, True),
        (int_to_int, ProtocolEmpty, True),
        (int_to_int, ProtocolF, False),
        (int_to_int, ProtocolCallAndF, False),
        (int_to_int, ProtocolCallAndAttr, False),
        (int_to_int, Callable[..., int], True),
        (Callable[..., int], Callable[[int], int], True),
        (int_to_int, Callable[..., str], False),
        (Callable[..., int], Callable[..., int], True),
        (Callable[..., int], Callable[..., str], False),
        (identity, Callable[..., int], True),
        (type[ConcreteInit], Callable[..., ConcreteInit], True),
        (ConcreteCall, Callable[..., int], True),
        (ProtocolCall, Callable[..., int], True),
        (Callable[..., int], ProtocolCall, True),
        (ConcreteEmpty, Callable[..., int], False),
        (ReturnsOf[int], ReturnsOf[int | str], True),
        (ReturnsOf[int | str], ReturnsOf[int], False),
        (int_to_int, ProtocolCallAndName, True),
        (Callable[..., int], ProtocolCallAndName, True),
        (Callable[..., str], ProtocolCallAndName, False),
        (int_to_int, ProtocolNameInt, False),
        (int_to_int, ProtocolHash, True),
        (ConcreteCall, ProtocolCallAndName, False),
        (int_to_int, Callable, True),
        (Callable, Callable[[int], int], True),
        (Callable, Callable[[int], str], True),
        (Callable, Callable[..., Any], True),
        (Callable[..., Any], Callable, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_callable_kinds_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType, types.FunctionType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_ellipsis() -> None:
    r, s = helpers.registry(builtins.int)
    ellipsis = runtime.convert_and_add(r, s, Callable[..., int])
    assert ellipsis == m.Callable(parameters=constants.ANY_PARAMS, returns=m.ClassName("builtins->int"))
    assert repr(ellipsis) == "Callable[..., builtins->int]"
    assert runtime.convert_and_add(r, s, Callable) == m.Callable(parameters=constants.ANY_PARAMS, returns=m.Any())
