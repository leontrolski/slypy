"""The first parameter of a method is whatever the method is read from, which it can be annotated to say more about.

A type var that `self` is annotated with (or `cls` with the `type` of, for a `classmethod`) is how `Self` was spelt
before `Self`. When a method is bound it is whatever the method is read from, and the method stays generic in the rest
of its type vars.

Any other annotation is what the method has to be read from, which solves the type vars that the annotation mentions.
A method that cannot be read is not there, although a protocol still asks for it of whatever is conforming.

An unbound method (`Shape.clone`) keeps whatever `self` is annotated with, in place of the `Self` that it otherwise
takes.

Reading a property calls its getter, so all of this goes for the `self` of one.
"""

from __future__ import annotations
from typing import Any, Callable, Protocol, Self, cast

import pytest
from slypy import metatypes as m, runtime
from slypy.check import align
from slypy.check.subtype import get_attr
from slypy.typeshed import builtins
from tests import helpers


class Other: ...


class Shape:
    def clone[S: Shape](self: S) -> S:
        return self

    @classmethod
    def make[S: Shape](cls: type[S]) -> S:
        return cls()

    def pair[S: Shape, T](self: S, x: T) -> tuple[S, T]:
        return self, x

    # The same as `SelfBound.same` in `test_self`, with `Self` spelt as a type var (which mypy has no way to say)
    def same[S: Shape, T: S](self: S, x: T) -> T:  # type: ignore[name-defined]
        return x

    def explicit(self: Self) -> Self:
        return self

    @classmethod
    def explicit_make(cls: type[Self]) -> Self:
        return cls()

    @property
    def me[S: Shape](self: S) -> S:
        return self


class Circle(Shape): ...


class Box[T]:
    def clone[S: Box[Any]](self: S) -> S:
        return self

    @classmethod
    def make[S: Box[Any]](cls: type[S]) -> S:
        return cls()

    def total(self: Box[int]) -> int:
        return 1

    def flatten[U](self: Box[Box[U]]) -> Box[U]: ...  # type: ignore[empty-body]

    @classmethod
    def make_int(cls: type[Box[int]]) -> int:
        return 1

    @property
    def size(self: Box[int]) -> int:
        return 1


class IntBox(Box[int]): ...


class Factory:
    @classmethod
    def create[T](cls: Callable[[], T]) -> T:
        return cls()


class Call:
    def __call__(self: Callable[[], int]) -> int:
        return 1


def make_box[T]() -> Box[T]:
    return Box()


class Cell[T]:
    value: T

    def both[U](self: Cell[U], y: U) -> U:
        return y


class Init[T]:
    def __init__(self: Init[int], x: int) -> None: ...


class InitStr(Init[str]): ...


class InitSub[T](Init[int]): ...


class InitSubT[T](Init[T]): ...


class InitU[T]:
    def __init__[U](self: InitU[list[U]], x: U) -> None: ...


class ProtocolCopy(Protocol):
    def copy[C: ProtocolCopy](self: C) -> C: ...


class CopyOwn:
    def copy(self) -> CopyOwn:
        return self


class CopyExplicit:
    def copy[C: CopyExplicit](self: C) -> C:
        return self


class CopyOther:
    def copy(self) -> CopyOwn:
        return CopyOwn()


class ProtocolClone(Protocol):
    def clone(self) -> Shape: ...


class ProtocolCloneOther(Protocol):
    def clone(self) -> Other: ...


class ProtocolSelfClone(Protocol):
    def clone(self) -> Self: ...


class ProtocolCloneBox(Protocol):
    def clone(self) -> Box[int]: ...


class ProtocolTotal(Protocol):
    def total(self) -> int: ...


class ProtocolTotalInt[T](Protocol):
    def total(self: ProtocolTotalInt[int]) -> int: ...


class Total:
    def total(self) -> int:
        return 1


# result: b = a
# The type var of `self` is whatever the method is read from
_explicit_self_1: Callable[[], Shape] = Shape().clone
_explicit_self_2: Callable[[], Circle] = Circle().clone
_explicit_self_3: Callable[[], Shape] = Circle().clone
_explicit_self_4: Callable[[], Circle] = Shape().clone  # type: ignore[assignment]
_explicit_self_5: Callable[[], Other] = Shape().clone  # type: ignore[assignment]
# And that of `cls` is what it is an instance of
_explicit_self_6: Callable[[], Shape] = Shape.make
_explicit_self_7: Callable[[], Circle] = Circle.make
_explicit_self_8: Callable[[], Circle] = Shape.make  # type: ignore[assignment]
_explicit_self_9: Callable[[], Other] = Shape.make  # type: ignore[assignment]
_explicit_self_10: Callable[[], Circle] = Circle().make
_explicit_self_11: Callable[[], Circle] = Shape().make  # type: ignore[assignment]
# The method is still generic in its other type vars
_explicit_self_12: Callable[[int], tuple[Circle, int]] = Circle().pair
_explicit_self_13: Callable[[int], tuple[Circle, str]] = Circle().pair  # type: ignore[assignment]
_explicit_self_14: Callable[[int], tuple[Other, int]] = Circle().pair  # type: ignore[assignment]
# `Self` can be explicit
_explicit_self_15: Callable[[], Circle] = Circle().explicit
_explicit_self_16: Callable[[], Circle] = Shape().explicit  # type: ignore[assignment]
_explicit_self_17: Callable[[], Circle] = Circle.explicit_make
_explicit_self_18: Callable[[], Circle] = Shape.explicit_make  # type: ignore[assignment]
# What the method is read from can be generic
_explicit_self_19: Callable[[], Box[int]] = Box[int]().clone
_explicit_self_20: Callable[[], Box[str]] = Box[int]().clone  # type: ignore[assignment]
_explicit_self_21: Callable[[], IntBox] = IntBox().clone
_explicit_self_22: Callable[[], Box[int]] = Box[int].make
_explicit_self_23: Callable[[], Box[str]] = Box[int].make  # type: ignore[assignment]
_explicit_self_24: Callable[[], IntBox] = IntBox.make
_explicit_self_25: Callable[[], Box[int]] = Box.make
# And so can a property
_explicit_self_26: Circle = Circle().me
_explicit_self_27: Circle = Shape().me  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (Shape, "clone", Callable[[], Shape], True),
        (Circle, "clone", Callable[[], Circle], True),
        (Circle, "clone", Callable[[], Shape], True),
        (Shape, "clone", Callable[[], Circle], False),
        (Shape, "clone", Callable[[], Other], False),
        (type[Shape], "make", Callable[[], Shape], True),
        (type[Circle], "make", Callable[[], Circle], True),
        (type[Shape], "make", Callable[[], Circle], False),
        (type[Shape], "make", Callable[[], Other], False),
        (Circle, "make", Callable[[], Circle], True),
        (Shape, "make", Callable[[], Circle], False),
        (Circle, "pair", Callable[[int], tuple[Circle, int]], True),
        (Circle, "pair", Callable[[int], tuple[Circle, str]], False),
        (Circle, "pair", Callable[[int], tuple[Other, int]], False),
        (Circle, "explicit", Callable[[], Circle], True),
        (Shape, "explicit", Callable[[], Circle], False),
        (type[Circle], "explicit_make", Callable[[], Circle], True),
        (type[Shape], "explicit_make", Callable[[], Circle], False),
        (Box[int], "clone", Callable[[], Box[int]], True),
        (Box[int], "clone", Callable[[], Box[str]], False),
        (IntBox, "clone", Callable[[], IntBox], True),
        (type[Box[int]], "make", Callable[[], Box[int]], True),
        (type[Box[int]], "make", Callable[[], Box[str]], False),
        (type[IntBox], "make", Callable[[], IntBox], True),
        (type[Box], "make", Callable[[], Box[int]], True),
        (Circle, "me", Circle, True),
        (Shape, "me", Circle, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_explicit_self_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


# result: b = a
# A method can only be read from what its `self` is annotated with
_explicit_self_bound_1: Callable[[], int] = Box[int]().total
_explicit_self_bound_2: Callable[[], int] = IntBox().total
_explicit_self_bound_3: Callable[[], int] = Box[str]().total  # type: ignore[misc]
_explicit_self_bound_4: Callable[[], int] = Box[int].make_int
_explicit_self_bound_5: Callable[[], int] = Box[int]().make_int
_explicit_self_bound_6: Callable[[], int] = Box[str].make_int  # type: ignore[misc]
_explicit_self_bound_7: Callable[[], int] = Box.make_int  # type: ignore[misc]
# Which solves the type vars that it mentions
_explicit_self_bound_8: Callable[[], Box[int]] = Box[Box[int]]().flatten
_explicit_self_bound_9: Callable[[], Box[int]] = Box[IntBox]().flatten
_explicit_self_bound_10: Callable[[], Box[str]] = Box[Box[int]]().flatten  # type: ignore[assignment]
_explicit_self_bound_11: Callable[[], Box[int]] = Box[int]().flatten  # type: ignore[misc]
_explicit_self_bound_12: Callable[[int], int] = Cell[int]().both
_explicit_self_bound_13: Callable[[str], str] = Cell[int]().both  # type: ignore[assignment]
# `Any` could be whatever `self` is annotated with
_explicit_self_bound_14: Callable[[], int] = Box[Any]().total
_explicit_self_bound_15: Callable[[], Box[str]] = Box[Any]().flatten
# A property that cannot be read is not there either
_explicit_self_bound_16: int = Box[int]().size
_explicit_self_bound_17: int = Box[str]().size  # type: ignore[misc]
# `self` can be annotated with a `Callable`, which reading the method is what it is compared to
_explicit_self_bound_18: Callable[[], Factory] = Factory.create
_explicit_self_bound_19: Callable[[], Factory] = Factory().create
_explicit_self_bound_20: Callable[[], Other] = Factory.create  # type: ignore[assignment]
_explicit_self_bound_21: Callable[[], int] = Call().__call__

FUTURE_ANY = pytest.mark.xfail(
    reason="FUTURE: a type var of `self` that `Any` says nothing about is solved as `object`, rather than `Any`",
)


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (Box[int], "total", Callable[[], int], True),
        (IntBox, "total", Callable[[], int], True),
        (Box[str], "total", Callable[[], int], False),
        (type[Box[int]], "make_int", Callable[[], int], True),
        (Box[int], "make_int", Callable[[], int], True),
        (type[Box[str]], "make_int", Callable[[], int], False),
        (type[Box], "make_int", Callable[[], int], False),
        (Box[Box[int]], "flatten", Callable[[], Box[int]], True),
        (Box[IntBox], "flatten", Callable[[], Box[int]], True),
        (Box[Box[int]], "flatten", Callable[[], Box[str]], False),
        (Box[int], "flatten", Callable[[], Box[int]], False),
        (Cell[int], "both", Callable[[int], int], True),
        (Cell[int], "both", Callable[[str], str], False),
        (Box[Any], "total", Callable[[], int], True),
        pytest.param(Box[Any], "flatten", Callable[[], Box[str]], True, marks=FUTURE_ANY),
        (Box[int], "size", int, True),
        (Box[str], "size", int, False),
        (type[Factory], "create", Callable[[], Factory], True),
        (Factory, "create", Callable[[], Factory], True),
        (type[Factory], "create", Callable[[], Other], False),
        (Call, "__call__", Callable[[], int], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_explicit_self_bound_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


def test_bound_self() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    box_int = runtime.convert_and_add(r, s, Box[int])
    box_box_int = runtime.convert_and_add(r, s, Box[Box[int]])
    assert isinstance(box_int, m.Specialized) and isinstance(box_box_int, m.Specialized)
    # The type vars that `self` is annotated with are solved when the method is read
    assert get_attr(r, m.GetAttr(box_box_int, "flatten")) == m.Callable(
        name=m.FnName("tests.check.test_explicit_self->Box.flatten"),
        parameters=m.Params(),
        returns=box_int,
    )
    # A method that cannot be read is not there
    assert get_attr(r, m.GetAttr(box_int, "flatten")) == m.Unknown()


# result: b = a
# An unbound method keeps the annotation of `self`, wherever it is read from
_explicit_self_unbound_1: Callable[[Shape], Shape] = Shape.clone
_explicit_self_unbound_2: Callable[[Circle], Circle] = Shape.clone
_explicit_self_unbound_3: Callable[[Shape], Circle] = Shape.clone  # type: ignore[assignment]
_explicit_self_unbound_4: Callable[[Other], Other] = Shape.clone  # type: ignore[assignment]
_explicit_self_unbound_5: Callable[[Shape], Shape] = Circle.clone
_explicit_self_unbound_6: Callable[[Circle, int], tuple[Circle, int]] = Shape.pair
_explicit_self_unbound_7: Callable[[Circle, int], tuple[Circle, str]] = Shape.pair  # type: ignore[assignment]
_explicit_self_unbound_8: Callable[[Circle], Circle] = Shape.explicit
_explicit_self_unbound_9: Callable[[Shape], Circle] = Circle.explicit  # type: ignore[assignment]
_explicit_self_unbound_10: Callable[[Box[int]], Box[int]] = Box.clone
_explicit_self_unbound_11: Callable[[Box[int]], Box[str]] = Box.clone  # type: ignore[assignment]
# Which doesn't have to be a type var
_explicit_self_unbound_12: Callable[[Box[int]], int] = Box[str].total
_explicit_self_unbound_13: Callable[[Box[str]], int] = Box[str].total  # type: ignore[assignment]
_explicit_self_unbound_14: Callable[[Box[int]], int] = Box.total
_explicit_self_unbound_15: Callable[[Box[Box[int]]], Box[int]] = Box[str].flatten
_explicit_self_unbound_16: Callable[[Box[Box[int]]], Box[str]] = Box[str].flatten  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (type[Shape], "clone", Callable[[Shape], Shape], True),
        (type[Shape], "clone", Callable[[Circle], Circle], True),
        (type[Shape], "clone", Callable[[Shape], Circle], False),
        (type[Shape], "clone", Callable[[Other], Other], False),
        (type[Circle], "clone", Callable[[Shape], Shape], True),
        (type[Shape], "pair", Callable[[Circle, int], tuple[Circle, int]], True),
        (type[Shape], "pair", Callable[[Circle, int], tuple[Circle, str]], False),
        (type[Shape], "explicit", Callable[[Circle], Circle], True),
        (type[Circle], "explicit", Callable[[Shape], Circle], False),
        (type[Box], "clone", Callable[[Box[int]], Box[int]], True),
        (type[Box], "clone", Callable[[Box[int]], Box[str]], False),
        (type[Box[str]], "total", Callable[[Box[int]], int], True),
        (type[Box[str]], "total", Callable[[Box[str]], int], False),
        (type[Box], "total", Callable[[Box[int]], int], True),
        (type[Box[str]], "flatten", Callable[[Box[Box[int]]], Box[int]], True),
        (type[Box[str]], "flatten", Callable[[Box[Box[int]]], Box[str]], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_explicit_self_unbound_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


# result: b = cast(a, None), or b = a for a function
# The methods of a protocol are bound to whatever implements it
_explicit_self_e2e_1: ProtocolCopy = cast(CopyOwn, None)
_explicit_self_e2e_2: ProtocolCopy = cast(CopyExplicit, None)
_explicit_self_e2e_3: ProtocolCopy = cast(CopyOther, None)  # type: ignore[assignment]
_explicit_self_e2e_4: ProtocolCopy = cast(ProtocolCopy, None)
_explicit_self_e2e_5: ProtocolClone = cast(Shape, None)
_explicit_self_e2e_6: ProtocolClone = cast(Circle, None)
_explicit_self_e2e_7: ProtocolCloneOther = cast(Shape, None)  # type: ignore[assignment]
_explicit_self_e2e_8: ProtocolSelfClone = cast(Shape, None)
_explicit_self_e2e_9: ProtocolSelfClone = cast(Circle, None)
# What a method is read from can have type vars that are still being solved for
_explicit_self_e2e_10: Callable[[], ProtocolCloneBox] = make_box
_explicit_self_e2e_11: Callable[[], ProtocolCloneOther] = make_box  # type: ignore[assignment]
# Which reading the method solves: `total` can only be read from a `Box[int]`
_explicit_self_e2e_12: Callable[[], ProtocolTotal] = make_box
# A protocol still asks for a method that cannot be bound to what is conforming
_explicit_self_e2e_13: ProtocolTotalInt[str] = cast(Total, None)
_explicit_self_e2e_14: ProtocolTotalInt[str] = cast(Other, None)  # type: ignore[assignment]
_explicit_self_e2e_15: ProtocolTotalInt[str] = cast(int, None)  # type: ignore[assignment]
# Calling a class constructs what the `self` of its `__init__` is annotated with
_explicit_self_e2e_16: Callable[[int], Init[int]] = Init
_explicit_self_e2e_17: Callable[[int], Init[str]] = Init  # type: ignore[assignment]
_explicit_self_e2e_18: Callable[[int], Init[int]] = Init[int]
_explicit_self_e2e_19: Callable[[int], Init[str]] = Init[str]  # type: ignore[assignment]
# Which stays generic in the type vars of `__init__`
_explicit_self_e2e_20: Callable[[int], InitU[list[int]]] = InitU
_explicit_self_e2e_21: Callable[[int], InitU[int]] = InitU  # type: ignore[assignment]
# An inherited `__init__` still constructs the class that is called
_explicit_self_e2e_22: Callable[[int], InitSub[str]] = InitSub
_explicit_self_e2e_23: Callable[[str], InitSub[str]] = InitSub  # type: ignore[assignment]
_explicit_self_e2e_24: Callable[[int], InitSubT[int]] = InitSubT
# See the DISAGREEs below
_explicit_self_e2e_25: Callable[[int], Init[int]] = Init[str]
_explicit_self_e2e_26: Callable[[int], InitStr] = InitStr
_explicit_self_e2e_27: ProtocolTotal = cast(Box[int], None)
_explicit_self_e2e_28: ProtocolTotal = cast(Box[str], None)

FUTURE_INHERITED_INIT = pytest.mark.xfail(
    reason="FUTURE: solving the type vars of a bare class from the `self` of an `__init__` that it inherits",
)

DISAGREE_INIT = pytest.mark.xfail(
    reason="DISAGREE: mypy constructs what `self` is annotated with, whatever the class is specialized with. "
    "We cannot construct what `self` cannot be (like `ty`), so these are `False`"
)
DISAGREE_PROTOCOL = pytest.mark.xfail(
    reason="DISAGREE: mypy does not compare `self` when conforming to a protocol. "
    "We do (like `ty`), as `Box[str]().total` cannot be read, so this is `False`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (CopyOwn, ProtocolCopy, True),
        (CopyExplicit, ProtocolCopy, True),
        (CopyOther, ProtocolCopy, False),
        (ProtocolCopy, ProtocolCopy, True),
        (Shape, ProtocolClone, True),
        (Circle, ProtocolClone, True),
        (Shape, ProtocolCloneOther, False),
        (Shape, ProtocolSelfClone, True),
        (Circle, ProtocolSelfClone, True),
        (make_box, Callable[[], ProtocolCloneBox], True),
        (make_box, Callable[[], ProtocolCloneOther], False),
        (make_box, Callable[[], ProtocolTotal], True),
        (Total, ProtocolTotalInt[str], True),
        (Other, ProtocolTotalInt[str], False),
        (int, ProtocolTotalInt[str], False),
        (type[Init], Callable[[int], Init[int]], True),
        (type[Init], Callable[[int], Init[str]], False),
        (type[Init[int]], Callable[[int], Init[int]], True),
        (type[Init[str]], Callable[[int], Init[str]], False),
        (type[InitU], Callable[[int], InitU[list[int]]], True),
        (type[InitU], Callable[[int], InitU[int]], False),
        (type[InitSub], Callable[[int], InitSub[str]], True),
        (type[InitSub], Callable[[str], InitSub[str]], False),
        pytest.param(type[InitSubT], Callable[[int], InitSubT[int]], True, marks=FUTURE_INHERITED_INIT),
        pytest.param(type[Init[str]], Callable[[int], Init[int]], True, marks=DISAGREE_INIT),
        pytest.param(type[InitStr], Callable[[int], InitStr], True, marks=DISAGREE_INIT),
        (Box[int], ProtocolTotal, True),
        pytest.param(Box[str], ProtocolTotal, True, marks=DISAGREE_PROTOCOL),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_explicit_self_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def test_bound_method_stays_generic() -> None:
    r, s = helpers.registry()
    circle = runtime.assert_name_class(runtime.convert_and_add(r, s, Circle))
    fn = m.FnName("tests.check.test_explicit_self->Shape.pair")
    [_, t] = r.get(fn).type_vars
    assert isinstance(t, m.TypeVar)
    assert get_attr(r, m.GetAttr(circle, "pair")) == m.Callable(
        name=fn,
        type_vars=(t,),
        parameters=m.Params(either=(m.Param("x", t),)),
        returns=m.Tuple.make((circle, t)),
    )
    # A type var that is bound by the one of `self` is bound by whatever the method is read from
    same = get_attr(r, m.GetAttr(circle, "same"))
    assert isinstance(same, m.Callable)
    [t], [x] = same.type_vars, align.params_named(same.parameters).positionals
    assert isinstance(t, m.TypeVar)
    assert x.t == t
    assert t.bound == circle
