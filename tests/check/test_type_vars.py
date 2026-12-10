from __future__ import annotations
from typing import Any, Callable, Never, Protocol, cast
from slypy import metatypes as m
from slypy.check import subtype

import pytest
from slypy.typeshed import builtins
from tests import helpers


Object = m.ClassName("builtins->object")
Int = m.ClassName("builtins->int")
Bool = m.ClassName("builtins->bool")
Str = m.ClassName("builtins->str")
Box = m.ClassName("Box")
NeverType = m.Union.make()


def type_var(name: str, at: m.Name, bound: m.MetaType | tuple[m.MetaType, ...] = m.Intersection.make()) -> m.TypeVar:
    return m.TypeVar(name=name, index=0, at=at, bound=bound, variance=m.Variance.INFER_VARIANCE)


T = type_var("T", Box)
U = type_var("U", Box)
TBound = type_var("TBound", Box, Int)
TConstrained = type_var("TConstrained", Box, (Int, Str))
TBoundT = type_var("TBoundT", Box, T)
# What `self` is inside of `class Box[T]`
BoxT = m.Specialized(Box, m.Tuple.make((T,)))


@pytest.mark.parametrize(
    "a, b, is_subtype",
    [
        (T, T, True),
        (NeverType, T, True),
        (m.Any(), T, True),
        (Int, T, False),
        (m.Literal.make(1), T, False),
        (m.Type(Int), T, False),
        (m.Tuple.make((Int,)), T, False),
        (m.Callable(parameters=m.Params(), returns=Int), T, False),
        (m.Unknown(), T, False),
        # Being within the bound is not enough, as the type var could be any subtype of it
        (Int, TBound, False),
        (m.Literal.make(1), TBound, False),
        (Int, TConstrained, False),
        (Str, TConstrained, False),
        # Unions
        (m.Union.make(T, NeverType), T, True),
        (m.Union.make(T, Int), T, False),
        (Int, m.Union.make(T, Int), True),
        (Int, m.Union.make(T, Str), False),
        # Nested
        (m.Tuple.make((), T), m.Tuple.make((), T), True),
        (m.Tuple.make((), NeverType), m.Tuple.make((), T), True),
        (m.Tuple.make((), Int), m.Tuple.make((), T), False),
        (m.Tuple.make((Int, T)), m.Tuple.make((Int, T)), True),
        (m.Tuple.make((Int, Int)), m.Tuple.make((Int, T)), False),
        (m.Callable(parameters=m.Params(), returns=T), m.Callable(parameters=m.Params(), returns=T), True),
        (m.Callable(parameters=m.Params(), returns=Int), m.Callable(parameters=m.Params(), returns=T), False),
        # Attributes, as they are seen from inside of `class Box[T]`
        (m.GetAttr(BoxT, "t"), T, True),
        (T, m.GetAttr(BoxT, "t"), True),
        (m.GetAttr(BoxT, "x"), T, False),
        (Int, m.GetAttr(BoxT, "t"), False),
        (m.GetAttr(m.Specialized(Box, m.Tuple.make((Int,))), "t"), T, False),
        # A type var as `a` could be any type within its bound, so it is a subtype of whatever its bound is
        (T, U, False),
        (T, Object, True),
        (T, Int, False),
        (T, m.Any(), True),
        (T, m.Unknown(), False),
        (T, m.Literal.make(1), False),
        (T, m.Tuple.make((T,)), False),
        (TBound, Int, True),
        (TBound, Object, True),
        (TBound, Bool, False),
        (TBound, Str, False),
        (TBound, U, False),
        (TBound, m.Type(Int), False),
        # Every constraint has to be a subtype
        (TConstrained, Object, True),
        (TConstrained, Int, False),
        (TConstrained, Str, False),
        (TConstrained, m.Union.make(Int, Str), True),
        # A bound can be another type var
        (TBoundT, T, True),
        (TBoundT, U, False),
        (T, TBoundT, False),
        # Unions
        (T, m.Union.make(T, Int), True),
        (T, m.Union.make(U, Int), False),
        (TBound, m.Union.make(Int, Str), True),
        (TBound, m.Union.make(U, Str), False),
        (m.Union.make(T, Int), m.Union.make(T, Int), True),
        (m.Union.make(T, Int), m.Union.make(T, Str), False),
        (m.Union.make(T, TBound), T, False),
        (m.Union.make(TBound, Bool), Int, True),
        # Nested
        (m.Tuple.make((TBound,)), m.Tuple.make((Int,)), True),
        (m.Tuple.make((T,)), m.Tuple.make((Int,)), False),
        (m.Callable(parameters=m.Params(), returns=TBound), m.Callable(parameters=m.Params(), returns=Int), True),
        (m.Callable(parameters=m.Params(), returns=T), m.Callable(parameters=m.Params(), returns=U), False),
        (m.GetAttr(BoxT, "t"), Object, True),
        (m.GetAttr(BoxT, "t"), Int, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_var(a: m.MetaType, b: m.MetaType, is_subtype: bool) -> None:
    registry = m.Registry()
    registry.add(Object, m.Class(Object, (), (), ()))
    registry.add(Int, m.Class(Int, (), (Object,), ()))
    registry.add(Bool, m.Class(Bool, (), (Int,), ()))
    registry.add(Str, m.Class(Str, (), (Object,), ()))
    registry.add(Box, m.Class(Box, (T,), (), (m.Field("t", T), m.Field("x", Int))))
    actual = subtype.issubtype(registry, a, b)
    assert (actual is None) == is_subtype, repr(actual)


def test_issubtype_type_var_message() -> None:
    actual = subtype.issubtype(m.Registry(), Int, T)
    assert repr(actual) == "builtins->int is not a subtype of type var T@Box, which could be any type within its bound"


def test_issubtype_type_var_a_message() -> None:
    registry = m.Registry()
    registry.add(Int, m.Class(Int, (), (), ()))
    actual = subtype.issubtype(registry, TBound, m.Literal.make(1))
    assert repr(actual) == (
        "type var TBound@Box is not a subtype of Literal[1] because:\n"
        "  cannot compare non-literal builtins->int to literal Literal[1]"
    )


class ProtocolCall(Protocol):
    def __call__[T](self, x: T) -> T: ...


class ProtocolCallToInt(Protocol):
    def __call__[T](self, x: T) -> int: ...


class ProtocolCallBound(Protocol):
    def __call__[T: int](self, x: T) -> T: ...


class ProtocolCallBoundToInt(Protocol):
    def __call__[T: int](self, x: T) -> int: ...


class ProtocolCallTuple(Protocol):
    def __call__[T](self) -> tuple[T, ...]: ...


class ProtocolCallUnion(Protocol):
    def __call__[T](self) -> T | int: ...


class ProtocolMethod(Protocol):
    def f[T](self) -> tuple[T, ...]: ...


class ProtocolGet[T](Protocol):
    def get(self) -> T: ...


class ConcreteInts:
    def f(self) -> tuple[int, ...]:
        return ()


class ConcreteNevers:
    def f(self) -> tuple[Never, ...]:
        return ()


class ConcreteGeneric:
    def f[T](self) -> tuple[T, ...]:
        return ()


class ConcreteGet:
    def get(self) -> int:
        return 1


class GenericGet[T]:
    def get(self) -> T: ...  # type: ignore[empty-body]


class GenericPair[T]:
    def pair[U](self, x: U) -> tuple[T, U]: ...  # type: ignore[empty-body]


class ProtocolPair(Protocol):
    def pair(self, x: int) -> tuple[int, int]: ...


class ProtocolPairStr(Protocol):
    def pair(self, x: int) -> tuple[int, str]: ...


class ListOfInt(list[int]): ...


def int_to_int(x: int) -> int:
    return x


def object_to_int(x: object) -> int:
    return 1


def str_to_int(x: str) -> int:
    return 1


def to_int() -> int:
    return 1


def to_str() -> str:
    return ""


def to_ints() -> tuple[int, ...]:
    return ()


def to_nevers() -> tuple[Never, ...]:
    return ()


def to_anys() -> tuple[Any, ...]:
    return ()


def identity[T](x: T) -> T:
    return x


def discard[T](x: T) -> int:
    return 1


def bounded[T: int](x: T) -> T:
    return x


def constrained[T: (int, str)](x: T) -> T:
    return x


# result: b = a
# The type vars of `b` are opaque, `a` has to work whatever they are
_type_var_1: ProtocolCall = int_to_int  # type: ignore[assignment]
_type_var_2: ProtocolCallTuple = to_ints  # type: ignore[assignment]
_type_var_3: ProtocolCallTuple = to_nevers
_type_var_4: ProtocolCallTuple = to_anys
_type_var_5: ProtocolCallUnion = to_int
_type_var_6: ProtocolCallUnion = to_str  # type: ignore[assignment]
_type_var_7: ProtocolMethod = cast(ConcreteInts, None)  # type: ignore[assignment]
_type_var_8: ProtocolMethod = cast(ConcreteNevers, None)
# Although whatever they are, they are within their bounds
_type_var_9: ProtocolCallToInt = object_to_int
_type_var_10: ProtocolCallToInt = int_to_int  # type: ignore[assignment]
_type_var_11: ProtocolCallBoundToInt = object_to_int
_type_var_12: ProtocolCallBoundToInt = int_to_int
_type_var_13: ProtocolCallBoundToInt = str_to_int  # type: ignore[assignment]
_type_var_14: ProtocolCallBound = int_to_int  # type: ignore[assignment]
# A bare generic is implicitly `X[Any]`, which `strict` only allows with `type-arg` ignored
_type_var_15: ProtocolGet[int] = cast(ConcreteGet, None)
_type_var_16: ProtocolGet = cast(ConcreteGet, None)  # type: ignore[type-arg]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (int_to_int, ProtocolCall, False),
        (to_ints, ProtocolCallTuple, False),
        (to_nevers, ProtocolCallTuple, True),
        (to_anys, ProtocolCallTuple, True),
        (to_int, ProtocolCallUnion, True),
        (to_str, ProtocolCallUnion, False),
        (ConcreteInts, ProtocolMethod, False),
        (ConcreteNevers, ProtocolMethod, True),
        (object_to_int, ProtocolCallToInt, True),
        (int_to_int, ProtocolCallToInt, False),
        (object_to_int, ProtocolCallBoundToInt, True),
        (int_to_int, ProtocolCallBoundToInt, True),
        (str_to_int, ProtocolCallBoundToInt, False),
        (int_to_int, ProtocolCallBound, False),
        (ConcreteGet, ProtocolGet[int], True),
        (ConcreteGet, ProtocolGet, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_var_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def swap[T, U](x: T, y: U) -> tuple[U, T]:
    return y, x


def same[T](x: T, y: T) -> T:
    return x


def first[T](xs: tuple[T, ...]) -> T:
    return xs[0]


def head[T](xs: list[T]) -> T:
    return xs[0]


def to_list[T](x: T) -> list[T]:
    return [x]


def strip[T](x: T | str) -> T: ...  # type: ignore[empty-body]


def strip_same[T](x: T | str, y: T) -> None: ...


def call[T](f: Callable[[], T]) -> T:
    return f()


def unused[T]() -> int:
    return 1


def pair[T]() -> tuple[T, T]: ...  # type: ignore[empty-body]


def empty[T: int]() -> tuple[T, ...]:
    return ()


def unwrap[T](x: ProtocolGet[T]) -> T:
    return x.get()


def make[T]() -> GenericGet[T]:
    return GenericGet()


def make_pair[T]() -> GenericPair[T]:
    return GenericPair()


# result: b = a
# The type vars of `a` are solved for, `a` only has to work for one specialization
_solve_1: Callable[[int], int] = identity
_solve_2: Callable[[int], str] = identity  # type: ignore[assignment]
_solve_3: Callable[[int], int | str] = identity
_solve_4: Callable[[bool], int] = identity
_solve_5: Callable[[int], bool] = identity  # type: ignore[assignment]
_solve_6: Callable[[Any], Any] = identity
_solve_7: Callable[[Never], int] = identity
_solve_8: Callable[[], int] = identity  # type: ignore[assignment]
_solve_9: Callable[[int, int], int] = identity  # type: ignore[assignment]
_solve_10: Callable[[tuple[int, ...]], tuple[int, ...]] = identity
_solve_11: Callable[[Callable[[], int]], Callable[[], int]] = identity
_solve_12: Callable[[tuple[int, ...]], int] = identity  # type: ignore[assignment]
_solve_13: Callable[[int], int] = discard
_solve_14: Callable[[int], str] = discard  # type: ignore[assignment]
_solve_15: Callable[[], int] = unused
_solve_16: Callable[[int, str], tuple[str, int]] = swap
_solve_17: Callable[[int, str], tuple[int, str]] = swap  # type: ignore[assignment]
# A type var is the union of everything it has to be a supertype of, see DISAGREE_JOIN below
_solve_18: Callable[[int, str], object] = same
_solve_19: Callable[[int, str], int | str] = same  # type: ignore[assignment]
_solve_20: Callable[[int, str], int] = same  # type: ignore[assignment]
_solve_21: Callable[[bool, int], int] = same
# Without anything to be a supertype of, it is the largest type it can be, or else `Never`
_solve_22: Callable[[], tuple[int, bool]] = pair
_solve_23: Callable[[], tuple[int, str]] = pair
# A solution has to be within the type var's bound, see DISAGREE_NEVER below
_solve_24: Callable[[bool], bool] = bounded
_solve_25: Callable[[str], str] = bounded  # type: ignore[assignment]
_solve_26: Callable[[object], object] = bounded  # type: ignore[assignment]
_solve_27: Callable[[], tuple[bool, ...]] = empty
_solve_28: Callable[[], tuple[object, ...]] = empty
_solve_29: Callable[[], tuple[str, ...]] = empty  # type: ignore[assignment]
# Or be one of its constraints
_solve_30: Callable[[int], int] = constrained
_solve_31: Callable[[str], str] = constrained
_solve_32: Callable[[bool], int] = constrained
_solve_33: Callable[[bool], bool] = constrained  # type: ignore[assignment]
_solve_34: Callable[[int | str], int | str] = constrained  # type: ignore[assignment]
_solve_35: Callable[[object], object] = constrained  # type: ignore[assignment]
# Type vars nested in tuples, unions, callables and generics
_solve_36: Callable[[tuple[int, ...]], int] = first
_solve_37: Callable[[tuple[int, ...]], str] = first  # type: ignore[assignment]
_solve_38: Callable[[int | str], int] = strip
_solve_39: Callable[[str], int] = strip
_solve_40: Callable[[int | str], str] = strip  # type: ignore[assignment]
_solve_41: Callable[[Callable[[], int]], int] = call
_solve_42: Callable[[Callable[[], int]], str] = call  # type: ignore[assignment]
_solve_43: Callable[[list[int]], int] = head
_solve_44: Callable[[list[int]], int | str] = head
_solve_45: Callable[[list[int]], str] = head  # type: ignore[assignment]
_solve_46: Callable[[ListOfInt], int] = head
_solve_47: Callable[[ListOfInt], str] = head  # type: ignore[assignment]
_solve_48: Callable[[int], list[int]] = to_list
_solve_49: Callable[[bool], list[int]] = to_list
_solve_50: Callable[[int], list[bool]] = to_list  # type: ignore[assignment]
_solve_51: Callable[[], GenericGet[int]] = make
# Protocols
_solve_52: Callable[[ConcreteGet], int] = unwrap
_solve_53: Callable[[ConcreteGet], str] = unwrap  # type: ignore[assignment]
_solve_54: Callable[[], ProtocolGet[int]] = make
# A solution can be one of the opaque type vars of `b`
_solve_55: ProtocolCall = identity
_solve_56: ProtocolCall = discard  # type: ignore[assignment]
_solve_57: ProtocolCall = bounded  # type: ignore[assignment]
_solve_58: ProtocolCallBound = identity
_solve_59: ProtocolCallBound = bounded
_solve_60: ProtocolCallBound = constrained  # type: ignore[assignment]
_solve_61: ProtocolCallBoundToInt = identity
_solve_62: ProtocolCallBoundToInt = constrained
_solve_63: ProtocolCallToInt = discard
_solve_64: ProtocolMethod = cast(ConcreteGeneric, None)
# A generic method is solved inside of whatever is solving for the type vars of what it is read from
_solve_65: Callable[[], ProtocolPair] = make_pair
_solve_66: Callable[[], ProtocolPairStr] = make_pair  # type: ignore[assignment]
# A union that a type var is in still says what the type var has to be a supertype of
_solve_67: Callable[[int, bool], None] = strip_same
_solve_68: Callable[[int, str], None] = strip_same

DISAGREE_JOIN = pytest.mark.xfail(
    reason="DISAGREE: mypy joins `int` and `str` to `object`, we solve `T` as `int | str`",
)
DISAGREE_NEVER = pytest.mark.xfail(
    reason="DISAGREE: mypy only solves `T` as `Never` when that is all its upper bounds have in common, "
    "we also do when that is all they have in common with the bound of `T`",
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (identity, Callable[[int], int], True),
        (identity, Callable[[int], str], False),
        (identity, Callable[[int], int | str], True),
        (identity, Callable[[bool], int], True),
        (identity, Callable[[int], bool], False),
        (identity, Callable[[Any], Any], True),
        (identity, Callable[[Never], int], True),
        (identity, Callable[[], int], False),
        (identity, Callable[[int, int], int], False),
        (identity, Callable[[tuple[int, ...]], tuple[int, ...]], True),
        (identity, Callable[[Callable[[], int]], Callable[[], int]], True),
        (identity, Callable[[tuple[int, ...]], int], False),
        (discard, Callable[[int], int], True),
        (discard, Callable[[int], str], False),
        (unused, Callable[[], int], True),
        (swap, Callable[[int, str], tuple[str, int]], True),
        (swap, Callable[[int, str], tuple[int, str]], False),
        (same, Callable[[int, str], object], True),
        pytest.param(same, Callable[[int, str], int | str], False, marks=DISAGREE_JOIN),
        (same, Callable[[int, str], int], False),
        (same, Callable[[bool, int], int], True),
        (pair, Callable[[], tuple[int, bool]], True),
        (pair, Callable[[], tuple[int, str]], True),
        (bounded, Callable[[bool], bool], True),
        (bounded, Callable[[str], str], False),
        (bounded, Callable[[object], object], False),
        (empty, Callable[[], tuple[bool, ...]], True),
        (empty, Callable[[], tuple[object, ...]], True),
        pytest.param(empty, Callable[[], tuple[str, ...]], False, marks=DISAGREE_NEVER),
        (constrained, Callable[[int], int], True),
        (constrained, Callable[[str], str], True),
        (constrained, Callable[[bool], int], True),
        (constrained, Callable[[bool], bool], False),
        (constrained, Callable[[int | str], int | str], False),
        (constrained, Callable[[object], object], False),
        (first, Callable[[tuple[int, ...]], int], True),
        (first, Callable[[tuple[int, ...]], str], False),
        (strip, Callable[[int | str], int], True),
        (strip, Callable[[str], int], True),
        (strip, Callable[[int | str], str], False),
        (call, Callable[[Callable[[], int]], int], True),
        (call, Callable[[Callable[[], int]], str], False),
        (head, Callable[[list[int]], int], True),
        (head, Callable[[list[int]], int | str], True),
        (head, Callable[[list[int]], str], False),
        (head, Callable[[ListOfInt], int], True),
        (head, Callable[[ListOfInt], str], False),
        (to_list, Callable[[int], list[int]], True),
        (to_list, Callable[[bool], list[int]], True),
        (to_list, Callable[[int], list[bool]], False),
        (make, Callable[[], GenericGet[int]], True),
        (unwrap, Callable[[ConcreteGet], int], True),
        (unwrap, Callable[[ConcreteGet], str], False),
        (make, Callable[[], ProtocolGet[int]], True),
        (identity, ProtocolCall, True),
        (discard, ProtocolCall, False),
        (bounded, ProtocolCall, False),
        (identity, ProtocolCallBound, True),
        (bounded, ProtocolCallBound, True),
        (constrained, ProtocolCallBound, False),
        (identity, ProtocolCallBoundToInt, True),
        (constrained, ProtocolCallBoundToInt, True),
        (discard, ProtocolCallToInt, True),
        (ConcreteGeneric, ProtocolMethod, True),
        (make_pair, Callable[[], ProtocolPair], True),
        (make_pair, Callable[[], ProtocolPairStr], False),
        (strip_same, Callable[[int, bool], None], True),
        (strip_same, Callable[[int, str], None], True),
        # The type vars of `a` are not the same type vars when they are in `b`
        (identity, identity, True),
        (identity, discard, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_type_var_solve_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_issubtype_type_var_solve_again() -> None:
    # Solving for `T` compares `int` to it, which comes to something else when it is not what is being solved for
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object)
    assert helpers.issubtype(r, s, strip_same, Callable[[str, int], None]) is None
    assert helpers.issubtype(r, s, strip_same, Callable[[int, bool], None]) is None


def test_issubtype_type_var_solve_message() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, identity, Callable[[int], str])
    assert repr(actual) == (
        "no specialization of def identity(x: T@tests.check.test_type_vars->identity) -> "
        "T@tests.check.test_type_vars->identity is a subtype of Callable[[builtins->int], builtins->str] because:\n"
        "  cannot solve type var T@tests.check.test_type_vars->identity, "
        "which has to be a supertype of builtins->int because:\n"
        "    builtins->int is not a subtype of builtins->str because:\n"
        "      builtins->object is not a subtype of builtins->str"
    )


def test_issubtype_type_var_solve_own_type_var() -> None:
    # Inside of `def f[T](x: T) -> T`, `f` can be specialized with a type that mentions its own `T`
    f = m.FnName("f")
    t = type_var("T", f)
    tuple_t = m.Tuple.make((t,))
    registry = m.Registry()
    registry.add(Object, m.Class(Object, (), (), ()))
    registry.add(
        f,
        m.Callable(
            name=f,
            type_vars=(t,),
            parameters=m.Params(either=(m.Param("x", t),)),
            returns=t,
        ),
    )

    def callable(parameter: m.MetaType, returns: m.MetaType) -> m.Callable:
        return m.Callable(
            parameters=m.Params(positional=(m.Param(None, parameter),)),
            returns=returns,
        )

    assert subtype.issubtype(registry, f, callable(tuple_t, tuple_t)) is None
    assert subtype.issubtype(registry, f, callable(tuple_t, t)) is not None
    assert subtype.issubtype(registry, f, callable(t, tuple_t)) is not None
