"""A `ParamSpec` is whatever parameters a callable takes, and `m.Params` are what is in its place.

It is not a `MetaType`, as it is only valid in a few places. A `m.ParamSpec` is one of the `type_vars` of a class,
protocol or callable, and it is the `spec` of a `m.Concatenate`: whatever comes after the `positional` ones.
`Callable[P, None]` is only it, `Callable[Concatenate[int, P], None]` has an `int` before it, and so does
`def f(x: int, *args: P.args, **kwargs: P.kwargs)`. `P.args` and `P.kwargs` are only how that is written (see
`runtime.convert_function`), neither of them is stored.

A `ParamSpec` is specialized as, and solved to, the `m.Params` of what it is, which go in its place after those before
it (see `metatypes._walk_concatenate`). So parameters are a `m.Concatenate` only while they end with a `ParamSpec`:
`Concatenate[int, ...]` is `m.Params`. It is one type var rather than one for each of `*args` and `**kwargs`, as a
parameter that can be passed either way is in both of them. It is invariant.

Parameters are the type of the arguments of a call, so `[int]` is a subtype of `[object]`: a callable is contravariant
in them, the same as it is in each of its parameters (see `subtype.issubtype_params`).
"""

from __future__ import annotations
from typing import Any, Callable, Concatenate, Generic, ParamSpec, Protocol, TypeVar, cast

import pytest
from slypy import constants, errors, metatypes as m, runtime
from slypy.check import align, solve, subtype, variance
from slypy.typeshed import builtins
from tests import helpers

P = ParamSpec("P")
Q = ParamSpec("Q")
POld = ParamSpec("POld")
ROld = TypeVar("ROld")


def evaluate(t: object) -> object:
    """A type is a `str` where mypy cannot have it as a value: when it mentions `P`, or has `...` as a type arg."""
    return eval(t) if isinstance(t, str) else t


class AnyArgs(Protocol):
    def __call__(self, *args: Any, **kwargs: Any) -> None: ...


class AnyObject(Protocol):
    def __call__(self, *args: object, **kwargs: object) -> None: ...


class OnlyArgsObject(Protocol):
    def __call__(self, *args: object) -> None: ...


class IntThenObject(Protocol):
    def __call__(self, x: int, /, *args: object, **kwargs: object) -> None: ...


class XThenObject(Protocol):
    def __call__(self, x: int, *args: object, **kwargs: object) -> None: ...


class ProtoP[**P](Protocol):
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> None: ...


class ProtoIntP[**P](Protocol):
    def __call__(self, x: int, /, *args: P.args, **kwargs: P.kwargs) -> None: ...


class ProtoXP[**P](Protocol):
    def __call__(self, x: int, *args: P.args, **kwargs: P.kwargs) -> None: ...


class ProtoCall[**P](Protocol):
    def call(self, *args: P.args, **kwargs: P.kwargs) -> None: ...


class ProtoTwo(Protocol):
    def __call__(self, x: int, y: str) -> None: ...


class ProtoY(Protocol):
    def __call__(self, y: str) -> None: ...


class ProtoPosY(Protocol):
    def __call__(self, x: int, /, y: str) -> None: ...


class ProtoXDefault(Protocol):
    def __call__(self, x: int = 0) -> None: ...


class ProtoKw(Protocol):
    def __call__(self, *, k: str) -> None: ...


class ProtoArgsKwargs(Protocol):
    def __call__(self, *args: int, **kwargs: str) -> None: ...


class Box[**P]:
    f: Callable[P, None]

    def call(self, *args: P.args, **kwargs: P.kwargs) -> None: ...


class Pre[T, **P]:
    first: T
    f: Callable[P, T]


class Old(Generic[POld]):
    f: Callable[POld, None]


class Sub(Box[int, str]): ...


class SubGeneric[**P](Box[Concatenate[int, P]]): ...


class Default[**P = [int, str]]:
    f: Callable[P, None]


class DefaultAny[**P = ...]:
    f: Callable[P, None]


class Init[**P]:
    def __init__(self, f: Callable[P, None]) -> None: ...


class InitArgs[**P]:
    def __init__(self, *args: P.args, **kwargs: P.kwargs) -> None: ...


def identity[**P, R](f: Callable[P, R]) -> Callable[P, R]: ...  # type: ignore[empty-body]


def add_int[**P, R](f: Callable[P, R]) -> Callable[Concatenate[int, P], R]: ...  # type: ignore[empty-body]


def remove_int[**P, R](f: Callable[Concatenate[int, P], R]) -> Callable[P, R]: ...  # type: ignore[empty-body]


def call[**P, R](f: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> R: ...  # type: ignore[empty-body]


def pair[**P](f: Callable[P, None], g: Callable[P, None]) -> Callable[P, None]: ...  # type: ignore[empty-body]


def make[**P]() -> Callable[P, None]: ...  # type: ignore[empty-body]


def take[**P](f: Callable[P, None]) -> None: ...


def wrap[**P](f: Callable[P, None]) -> Box[P]: ...  # type: ignore[empty-body]


def unwrap[**P](b: Box[P]) -> Callable[P, None]: ...  # type: ignore[empty-body]


def old(f: Callable[POld, ROld]) -> Callable[POld, ROld]: ...  # type: ignore[empty-body]


def as_x[**P](f: Callable[P, None]) -> ProtoXP[P]: ...  # type: ignore[empty-body]


class _Same[**P]:
    def same[**Q](self, q: Callable[Q, None]) -> None:
        # result: b = cast(a, None)
        # Where it is not solved, a `ParamSpec` is only itself: it could be any parameters
        _same_1: Callable[P, None] = cast(Callable[P, None], None)
        _same_2: Callable[P, None] = cast(Callable[Q, None], None)  # type: ignore[assignment]
        _same_3: Callable[P, None] = cast(Callable[[int], None], None)  # type: ignore[assignment]
        _same_4: Callable[P, None] = cast(Callable[[], None], None)  # type: ignore[assignment]
        _same_5: Callable[[int], None] = cast(Callable[P, None], None)  # type: ignore[assignment]
        _same_6: Callable[P, object] = cast(Callable[P, str], None)
        _same_7: Callable[P, int] = cast(Callable[P, str], None)  # type: ignore[assignment]
        # `Concatenate` is the positional parameters before it, which are contravariant
        _same_8: Callable[Concatenate[int, P], None] = cast(Callable[Concatenate[int, P], None], None)
        _same_9: Callable[Concatenate[int, P], None] = cast(Callable[Concatenate[object, P], None], None)
        _same_10: Callable[Concatenate[object, P], None] = cast(Callable[Concatenate[int, P], None], None)  # type: ignore[assignment]
        _same_11: Callable[Concatenate[int, P], None] = cast(Callable[P, None], None)  # type: ignore[assignment]
        _same_12: Callable[P, None] = cast(Callable[Concatenate[int, P], None], None)  # type: ignore[assignment]
        _same_13: Callable[Concatenate[int, str, P], None] = cast(Callable[Concatenate[int, P], None], None)  # type: ignore[assignment]
        _same_14: Callable[Concatenate[int, P], None] = cast(Callable[Concatenate[int, str, P], None], None)  # type: ignore[assignment]
        _same_15: Callable[Concatenate[int, P], None] = cast(Callable[Concatenate[int, Q], None], None)  # type: ignore[assignment]
        # `...` is compatible with whatever it is, after what else is before it
        _same_16: Callable[P, None] = cast(Callable[..., None], None)
        _same_17: Callable[..., None] = cast(Callable[P, None], None)
        _same_18: Callable[Concatenate[int, P], None] = cast(Callable[..., None], None)
        _same_19: Callable[Concatenate[int, P], None] = cast(Callable[Concatenate[int, ...], None], None)
        _same_20: Callable[Concatenate[int, P], None] = cast(Callable[Concatenate[str, ...], None], None)  # type: ignore[assignment]
        _same_21: Callable[Concatenate[int, P], None] = cast(Callable[Concatenate[int, str, ...], None], None)  # type: ignore[assignment]
        _same_22: Callable[Concatenate[int, ...], None] = cast(Callable[Concatenate[int, P], None], None)
        _same_23: Callable[Concatenate[str, ...], None] = cast(Callable[Concatenate[int, P], None], None)  # type: ignore[assignment]
        _same_24: Callable[Concatenate[int, ...], None] = cast(Callable[P, None], None)  # type: ignore[assignment]
        _same_25: Callable[Concatenate[int, str, ...], None] = cast(Callable[Concatenate[int, P], None], None)  # type: ignore[assignment]
        _same_26: AnyArgs = cast(Callable[P, None], None)
        _same_27: Callable[P, None] = cast(AnyArgs, None)
        # What takes any arguments takes whatever it is, which only `...` is the other way around
        _same_28: Callable[P, None] = cast(AnyObject, None)
        _same_29: AnyObject = cast(Callable[P, None], None)  # type: ignore[assignment]
        _same_30: Callable[P, None] = cast(OnlyArgsObject, None)  # type: ignore[assignment]
        _same_31: Callable[Concatenate[int, P], None] = cast(IntThenObject, None)
        _same_32: Callable[Concatenate[str, P], None] = cast(IntThenObject, None)  # type: ignore[assignment]
        # It could take `x` as a keyword too
        _same_33: Callable[Concatenate[int, P], None] = cast(XThenObject, None)  # type: ignore[assignment]
        # `*args: P.args, **kwargs: P.kwargs` are the same parameters
        _same_34: Callable[P, None] = cast(ProtoP[P], None)
        _same_35: ProtoP[P] = cast(Callable[P, None], None)
        _same_36: ProtoP[P] = cast(ProtoP[Q], None)  # type: ignore[assignment]
        _same_37: Callable[Concatenate[int, P], None] = cast(ProtoIntP[P], None)
        _same_38: ProtoIntP[P] = cast(Callable[Concatenate[int, P], None], None)
        _same_39: ProtoP[P] = cast(ProtoIntP[P], None)  # type: ignore[assignment]
        _same_40: ProtoP[Concatenate[int, P]] = cast(ProtoIntP[P], None)
        _same_41: ProtoIntP[P] = cast(ProtoP[Concatenate[int, P]], None)
        _same_42: ProtoP[...] = cast(ProtoP[P], None)
        # As an arg of a generic
        _same_43: Box[P] = cast(Box[P], None)
        _same_44: Box[P] = cast(Box[Q], None)  # type: ignore[assignment]
        _same_45: Box[P] = cast(Box[Concatenate[int, P]], None)  # type: ignore[assignment]
        _same_46: Box[Concatenate[int, P]] = cast(Box[Concatenate[int, P]], None)
        _same_47: Box[P] = cast(Box[int], None)  # type: ignore[assignment]
        _same_48: Box[int] = cast(Box[P], None)  # type: ignore[assignment]
        _same_49: Box[...] = cast(Box[P], None)
        # It is what the `ParamSpec` of something else is solved as, along with what is before it
        _same_57: Callable[[Callable[P, None]], Callable[P, None]] = identity
        _same_58: Callable[[Callable[P, None]], Callable[Q, None]] = identity  # type: ignore[assignment]
        _same_59: Callable[[Callable[Concatenate[int, P], None]], Callable[Concatenate[int, P], None]] = identity
        _same_60: Callable[[Callable[Concatenate[int, P], None]], Callable[P, None]] = identity  # type: ignore[assignment]
        _same_61: Callable[[Callable[P, None]], Callable[Concatenate[int, P], None]] = add_int
        _same_62: Callable[[Callable[P, None]], Callable[P, None]] = add_int  # type: ignore[assignment]
        _same_63: Callable[[Callable[Concatenate[int, P], None]], Callable[P, None]] = remove_int
        _same_64: Callable[[Callable[P, None]], Callable[P, None]] = remove_int  # type: ignore[assignment]
        _same_65: Callable[[Callable[P, None]], Box[P]] = wrap
        _same_66: Callable[[Callable[Concatenate[int, P], None]], Box[P]] = wrap  # type: ignore[assignment]
        # See DISAGREE_EMPTY below
        _same_50: Callable[[], None] = cast(Callable[P, None], None)
        # See DISAGREE_NAMED below
        _same_51: Callable[Concatenate[int, P], None] = cast(ProtoXP[P], None)  # type: ignore[assignment]
        _same_52: ProtoXP[P] = cast(Callable[Concatenate[int, P], None], None)  # type: ignore[assignment]
        _same_53: ProtoIntP[P] = cast(ProtoXP[P], None)  # type: ignore[assignment]
        _same_54: ProtoXP[P] = cast(ProtoIntP[P], None)  # type: ignore[assignment]
        # See DISAGREE_ELLIPSIS below
        _same_55: ProtoP[P] = cast(ProtoP[...], None)  # type: ignore[assignment]
        _same_56: Box[P] = cast(Box[...], None)  # type: ignore[assignment]


DISAGREE_EMPTY = pytest.mark.xfail(
    reason="DISAGREE: mypy has `Callable[P, None]` as what can be called with no arguments. It could be any parameters, "
    "including ones that have to be passed, so this is `False`"
)
DISAGREE_NAMED = pytest.mark.xfail(
    reason="DISAGREE: with `--extra-checks` (which is part of `--strict`), mypy has a parameter before "
    "`*args: P.args` as one that can still be passed by name, which those of `Concatenate` cannot. The typing spec has "
    "`def f(x: int, *args: P.args, **kwargs: P.kwargs)` as `Callable[Concatenate[int, P], None]`, so `x` is "
    "positional-only"
)
DISAGREE_ELLIPSIS = pytest.mark.xfail(
    reason="DISAGREE: mypy does not have `...` as compatible with a `ParamSpec` when it is a type arg, which it does "
    "when it is the parameters of a `Callable`. It is compatible wherever it is, so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        ("Callable[P, None]", "Callable[P, None]", True),
        ("Callable[Q, None]", "Callable[P, None]", False),
        (Callable[[int], None], "Callable[P, None]", False),
        (Callable[[], None], "Callable[P, None]", False),
        ("Callable[P, None]", Callable[[int], None], False),
        ("Callable[P, str]", "Callable[P, object]", True),
        ("Callable[P, str]", "Callable[P, int]", False),
        ("Callable[Concatenate[int, P], None]", "Callable[Concatenate[int, P], None]", True),
        ("Callable[Concatenate[object, P], None]", "Callable[Concatenate[int, P], None]", True),
        ("Callable[Concatenate[int, P], None]", "Callable[Concatenate[object, P], None]", False),
        ("Callable[P, None]", "Callable[Concatenate[int, P], None]", False),
        ("Callable[Concatenate[int, P], None]", "Callable[P, None]", False),
        ("Callable[Concatenate[int, P], None]", "Callable[Concatenate[int, str, P], None]", False),
        ("Callable[Concatenate[int, str, P], None]", "Callable[Concatenate[int, P], None]", False),
        ("Callable[Concatenate[int, Q], None]", "Callable[Concatenate[int, P], None]", False),
        (Callable[..., None], "Callable[P, None]", True),
        ("Callable[P, None]", Callable[..., None], True),
        (Callable[..., None], "Callable[Concatenate[int, P], None]", True),
        (Callable[Concatenate[int, ...], None], "Callable[Concatenate[int, P], None]", True),
        (Callable[Concatenate[str, ...], None], "Callable[Concatenate[int, P], None]", False),
        (Callable[Concatenate[int, str, ...], None], "Callable[Concatenate[int, P], None]", False),
        ("Callable[Concatenate[int, P], None]", Callable[Concatenate[int, ...], None], True),
        ("Callable[Concatenate[int, P], None]", Callable[Concatenate[str, ...], None], False),
        ("Callable[P, None]", Callable[Concatenate[int, ...], None], False),
        ("Callable[Concatenate[int, P], None]", Callable[Concatenate[int, str, ...], None], False),
        ("Callable[P, None]", AnyArgs, True),
        (AnyArgs, "Callable[P, None]", True),
        (AnyObject, "Callable[P, None]", True),
        ("Callable[P, None]", AnyObject, False),
        (OnlyArgsObject, "Callable[P, None]", False),
        (IntThenObject, "Callable[Concatenate[int, P], None]", True),
        (IntThenObject, "Callable[Concatenate[str, P], None]", False),
        (XThenObject, "Callable[Concatenate[int, P], None]", False),
        ("ProtoP[P]", "Callable[P, None]", True),
        ("Callable[P, None]", "ProtoP[P]", True),
        ("ProtoP[Q]", "ProtoP[P]", False),
        ("ProtoIntP[P]", "Callable[Concatenate[int, P], None]", True),
        ("Callable[Concatenate[int, P], None]", "ProtoIntP[P]", True),
        ("ProtoIntP[P]", "ProtoP[P]", False),
        ("ProtoIntP[P]", "ProtoP[Concatenate[int, P]]", True),
        ("ProtoP[Concatenate[int, P]]", "ProtoIntP[P]", True),
        ("ProtoP[P]", "ProtoP[...]", True),
        ("Box[P]", "Box[P]", True),
        ("Box[Q]", "Box[P]", False),
        ("Box[Concatenate[int, P]]", "Box[P]", False),
        ("Box[Concatenate[int, P]]", "Box[Concatenate[int, P]]", True),
        (Box[int], "Box[P]", False),
        ("Box[P]", Box[int], False),
        ("Box[P]", "Box[...]", True),
        (identity, "Callable[[Callable[P, None]], Callable[P, None]]", True),
        (identity, "Callable[[Callable[P, None]], Callable[Q, None]]", False),
        (identity, "Callable[[Callable[Concatenate[int, P], None]], Callable[Concatenate[int, P], None]]", True),
        (identity, "Callable[[Callable[Concatenate[int, P], None]], Callable[P, None]]", False),
        (add_int, "Callable[[Callable[P, None]], Callable[Concatenate[int, P], None]]", True),
        (add_int, "Callable[[Callable[P, None]], Callable[P, None]]", False),
        (remove_int, "Callable[[Callable[Concatenate[int, P], None]], Callable[P, None]]", True),
        (remove_int, "Callable[[Callable[P, None]], Callable[P, None]]", False),
        (wrap, "Callable[[Callable[P, None]], Box[P]]", True),
        (wrap, "Callable[[Callable[Concatenate[int, P], None]], Box[P]]", False),
        pytest.param("Callable[P, None]", Callable[[], None], True, marks=DISAGREE_EMPTY),
        pytest.param("ProtoXP[P]", "Callable[Concatenate[int, P], None]", False, marks=DISAGREE_NAMED),
        pytest.param("Callable[Concatenate[int, P], None]", "ProtoXP[P]", False, marks=DISAGREE_NAMED),
        pytest.param("ProtoXP[P]", "ProtoIntP[P]", False, marks=DISAGREE_NAMED),
        pytest.param("ProtoIntP[P]", "ProtoXP[P]", False, marks=DISAGREE_NAMED),
        pytest.param("ProtoP[...]", "ProtoP[P]", False, marks=DISAGREE_ELLIPSIS),
        pytest.param("Box[...]", "Box[P]", False, marks=DISAGREE_ELLIPSIS),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_same_e2e(a: object, b: object, expected: bool) -> None:
    r, _ = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    s = runtime.Scope(at=m.ClassName("Same"))  # as if inside of `class Same[**P]`
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


# result: b = cast(a, None)
# A `ParamSpec` is the parameters that are its arg, which can be written without the `[]` when it is the only type var
_class_1: Box[int, str] = cast(Box[int, str], None)
_class_2: Box[[int, str]] = cast(Box[int, str], None)
_class_3: Box[int] = cast(Box[int, str], None)  # type: ignore[assignment]
_class_4: Box[str, int] = cast(Box[int, str], None)  # type: ignore[assignment]
_class_5: Box[[]] = cast(Box[[]], None)
_class_6: Box[[]] = cast(Box[int], None)  # type: ignore[assignment]
_class_7: Pre[int, [str, bool]] = cast(Pre[int, [str, bool]], None)
_class_8: Pre[int, [str]] = cast(Pre[int, [str, bool]], None)  # type: ignore[assignment]
_class_9: Pre[object, [str]] = cast(Pre[int, [str]], None)  # type: ignore[assignment]
_class_10: Old[int, str] = cast(Old[[int, str]], None)
_class_11: Old[int] = cast(Old[int, str], None)  # type: ignore[assignment]
# `...` is compatible with whatever it is
_class_12: Box[...] = cast(Box[int, str], None)
_class_13: Box[int, str] = cast(Box[...], None)
_class_14: Box[int, str] = cast(Box, None)  # type: ignore[type-arg]
_class_15: Box = cast(Box[int, str], None)  # type: ignore[type-arg]
_class_16: Pre[int, ...] = cast(Pre[int, [str]], None)
_class_17: Pre[str, ...] = cast(Pre[int, [str]], None)  # type: ignore[assignment]
# Bases
_class_18: Box[int, str] = cast(Sub, None)
_class_19: Box[int] = cast(Sub, None)  # type: ignore[assignment]
_class_20: Box[int, str] = cast(SubGeneric[str], None)
_class_21: Box[str] = cast(SubGeneric[str], None)  # type: ignore[assignment]
_class_22: ProtoCall[int, str] = cast(Box[int, str], None)
_class_23: ProtoCall[int] = cast(Box[int, str], None)  # type: ignore[assignment]
_class_24: ProtoP[int, str] = cast(Box[int, str], None)  # type: ignore[assignment]
# A protocol is compared by what it has, so it is contravariant in the parameters of its `__call__`
_class_25: ProtoP[int, str] = cast(Callable[[int, str], None], None)
_class_26: Callable[[int, str], None] = cast(ProtoP[int, str], None)
_class_27: ProtoP[int, str] = cast(Callable[[int], None], None)  # type: ignore[assignment]
_class_28: ProtoP[[]] = cast(Callable[[], None], None)
_class_29: ProtoP[...] = cast(Callable[[int], None], None)
_class_30: Callable[[int], None] = cast(ProtoP[...], None)
_class_31: ProtoP[int] = cast(ProtoP[object], None)
_class_32: ProtoP[object] = cast(ProtoP[int], None)  # type: ignore[assignment]
_class_33: ProtoIntP[str] = cast(Callable[[int, str], None], None)
_class_34: Callable[[int, str], None] = cast(ProtoIntP[str], None)
_class_35: Callable[[str], None] = cast(ProtoIntP[str], None)  # type: ignore[assignment]
# The parameters that it is can be passed by name, when what is compared to them can be
_class_36: ProtoP[int, str] = cast(ProtoTwo, None)
_class_37: ProtoTwo = cast(ProtoP[int, str], None)  # type: ignore[assignment]
_class_38: ProtoXP[str] = cast(ProtoTwo, None)
_class_39: ProtoTwo = cast(ProtoXP[str], None)  # type: ignore[assignment]
# See DISAGREE_VARIANCE below
_class_40: Box[int] = cast(Box[object], None)
_class_41: Box[bool] = cast(Box[int], None)
_class_42: Box[object] = cast(Box[int], None)  # type: ignore[assignment]
# See DISAGREE_NAMED above
_class_43: ProtoXP[str] = cast(Callable[[int, str], None], None)  # type: ignore[assignment]

DISAGREE_VARIANCE = pytest.mark.xfail(
    reason="DISAGREE: mypy has a `ParamSpec` as contravariant in the parameters that it is, whatever a class does "
    "with it. We have it as invariant, as the typing spec does (and as `Box.f` can be set), so these are `False`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Box[int, str], Box[int, str], True),
        (Box[int, str], Box[[int, str]], True),
        (Box[int, str], Box[int], False),
        (Box[int, str], Box[str, int], False),
        (Box[[]], Box[[]], True),
        (Box[int], Box[[]], False),
        (Pre[int, [str, bool]], Pre[int, [str, bool]], True),
        (Pre[int, [str, bool]], Pre[int, [str]], False),
        (Pre[int, [str]], Pre[object, [str]], False),
        (Old[[int, str]], Old[int, str], True),
        (Old[int, str], Old[int], False),
        (Box[int, str], "Box[...]", True),
        ("Box[...]", Box[int, str], True),
        (Box, Box[int, str], True),
        (Box[int, str], Box, True),
        (Pre[int, [str]], "Pre[int, ...]", True),
        (Pre[int, [str]], "Pre[str, ...]", False),
        (Sub, Box[int, str], True),
        (Sub, Box[int], False),
        (SubGeneric[str], Box[int, str], True),
        (SubGeneric[str], Box[str], False),
        (Box[int, str], ProtoCall[int, str], True),
        (Box[int, str], ProtoCall[int], False),
        (Box[int, str], ProtoP[int, str], False),
        (Callable[[int, str], None], ProtoP[int, str], True),
        (ProtoP[int, str], Callable[[int, str], None], True),
        (Callable[[int], None], ProtoP[int, str], False),
        (Callable[[], None], ProtoP[[]], True),
        (Callable[[int], None], "ProtoP[...]", True),
        ("ProtoP[...]", Callable[[int], None], True),
        (ProtoP[object], ProtoP[int], True),
        (ProtoP[int], ProtoP[object], False),
        (Callable[[int, str], None], ProtoIntP[str], True),
        (ProtoIntP[str], Callable[[int, str], None], True),
        (ProtoIntP[str], Callable[[str], None], False),
        (ProtoTwo, ProtoP[int, str], True),
        (ProtoP[int, str], ProtoTwo, False),
        (ProtoTwo, ProtoXP[str], True),
        (ProtoXP[str], ProtoTwo, False),
        pytest.param(Box[object], Box[int], True, marks=DISAGREE_VARIANCE),
        pytest.param(Box[int], Box[bool], True, marks=DISAGREE_VARIANCE),
        (Box[int], Box[object], False),
        pytest.param(Callable[[int, str], None], ProtoXP[str], False, marks=DISAGREE_NAMED),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_class_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


def _attr() -> None:
    # result: b = cast(a, None).attr
    # Wherever it is the parameters, they are the ones that it is
    _attr_1: Callable[[int, str], None] = cast(Box[int, str], None).f
    _attr_2: Callable[[int], None] = cast(Box[int, str], None).f  # type: ignore[assignment]
    _attr_3: Callable[[int, str], None] = cast(Box[int, str], None).call
    _attr_4: Callable[[int], None] = cast(Box[int, str], None).call  # type: ignore[assignment]
    _attr_5: Callable[[], None] = cast(Box[[]], None).call
    _attr_6: Callable[[int], None] = cast(Box[[]], None).call  # type: ignore[assignment]
    _attr_7: Callable[[str, bool], int] = cast(Pre[int, [str, bool]], None).f
    _attr_8: Callable[[str, bool], str] = cast(Pre[int, [str, bool]], None).f  # type: ignore[assignment]
    _attr_9: Callable[[int, str], None] = cast(Old[int, str], None).f
    # `...` is any of them
    _attr_10: Callable[[int], None] = cast(Box[...], None).call
    _attr_11: Callable[[], None] = cast(Box[...], None).f
    _attr_12: Callable[[int], None] = cast(Box, None).f  # type: ignore[type-arg]
    # Those of a base, which come after the ones before it
    _attr_13: Callable[[int, str], None] = cast(Sub, None).call
    _attr_14: Callable[[int], None] = cast(Sub, None).call  # type: ignore[assignment]
    _attr_15: Callable[[int, str], None] = cast(SubGeneric[str], None).f
    _attr_16: Callable[[str], None] = cast(SubGeneric[str], None).f  # type: ignore[assignment]
    _attr_17: Callable[[int], None] = cast(SubGeneric[[]], None).call
    # Its default is what it is when there is no arg for it, which without one is `...`
    _attr_18: Callable[[int, str], None] = cast(Default, None).f
    _attr_19: Callable[[int], None] = cast(Default, None).f  # type: ignore[assignment]
    _attr_20: Callable[[int], None] = cast(Default[int], None).f
    _attr_21: Callable[[int], None] = cast(DefaultAny, None).f
    _attr_22: Callable[[int, str], None] = cast(DefaultAny, None).f


@pytest.mark.parametrize(
    "a, attr, b, expected",
    [
        (Box[int, str], "f", Callable[[int, str], None], True),
        (Box[int, str], "f", Callable[[int], None], False),
        (Box[int, str], "call", Callable[[int, str], None], True),
        (Box[int, str], "call", Callable[[int], None], False),
        (Box[[]], "call", Callable[[], None], True),
        (Box[[]], "call", Callable[[int], None], False),
        (Pre[int, [str, bool]], "f", Callable[[str, bool], int], True),
        (Pre[int, [str, bool]], "f", Callable[[str, bool], str], False),
        (Old[int, str], "f", Callable[[int, str], None], True),
        ("Box[...]", "call", Callable[[int], None], True),
        ("Box[...]", "f", Callable[[], None], True),
        (Box, "f", Callable[[int], None], True),
        (Sub, "call", Callable[[int, str], None], True),
        (Sub, "call", Callable[[int], None], False),
        (SubGeneric[str], "f", Callable[[int, str], None], True),
        (SubGeneric[str], "f", Callable[[str], None], False),
        (SubGeneric[[]], "call", Callable[[int], None], True),
        (Default, "f", Callable[[int, str], None], True),
        (Default, "f", Callable[[int], None], False),
        (Default[int], "f", Callable[[int], None], True),
        (DefaultAny, "f", Callable[[int], None], True),
        (DefaultAny, "f", Callable[[int, str], None], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_attr_e2e(a: object, attr: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    actual = helpers.issubtype_attr(r, s, evaluate(a), attr, evaluate(b))
    assert (actual is None) == expected, repr(actual)


# result: b = a
# A `ParamSpec` is solved as the parameters of whatever is in its place
_solve_1: Callable[[Callable[[int, str], bool]], Callable[[int, str], bool]] = identity
_solve_2: Callable[[Callable[[int, str], bool]], Callable[[int], bool]] = identity  # type: ignore[assignment]
_solve_3: Callable[[Callable[[], bool]], Callable[[], bool]] = identity
_solve_4: Callable[[Callable[[int, str], bool]], Callable[[int, str], int]] = identity
_solve_5: Callable[[Callable[[int, str], bool]], Callable[[int, str], str]] = identity  # type: ignore[assignment]
_solve_6: Callable[[Callable[[int, str], bool]], Callable[[int, str], bool]] = old
_solve_7: Callable[[Callable[[int, str], bool]], Callable[[int], bool]] = old  # type: ignore[assignment]
# What it returns is contravariant in them
_solve_8: Callable[[Callable[[int], bool]], Callable[[bool], bool]] = identity
_solve_9: Callable[[Callable[[bool], bool]], Callable[[int], bool]] = identity  # type: ignore[assignment]
# `...` is compatible with whatever it is solved as
_solve_10: Callable[[Callable[..., bool]], Callable[..., bool]] = identity
_solve_11: Callable[[Callable[..., bool]], Callable[[int], bool]] = identity
_solve_12: Callable[[Callable[[int], bool]], Callable[..., bool]] = identity
# From what it returns, and from what it takes
_solve_13: Callable[[], Callable[[int], None]] = make
_solve_14: Callable[[], Callable[..., None]] = make
_solve_15: Callable[[Callable[[int], None]], None] = take
_solve_16: Callable[[Callable[..., None]], None] = take
_solve_17: Callable[[int], None] = take  # type: ignore[assignment]
# It is one `Params`, which all of its bounds have to be
_solve_18: Callable[[Callable[[int], None], Callable[[int], None]], Callable[[int], None]] = pair
_solve_19: Callable[[Callable[[int], None], Callable[[str], None]], Callable[[int], None]] = pair  # type: ignore[assignment]
_solve_20: Callable[[Callable[[int], None], Callable[[bool], None]], Callable[[bool], None]] = pair
_solve_21: Callable[[Callable[[int], None], Callable[[bool], None]], Callable[[int], None]] = pair  # type: ignore[assignment]
_solve_22: Callable[[Callable[[int], None], Callable[..., None]], Callable[[int], None]] = pair
# Along with the names of what it is, and whether each of them has to be passed
_solve_23: Callable[[ProtoTwo], ProtoTwo] = identity
_solve_24: Callable[[ProtoTwo], Callable[[int, str], None]] = identity
_solve_25: Callable[[Callable[[int, str], None]], ProtoTwo] = identity  # type: ignore[assignment]
_solve_26: Callable[[ProtoKw], ProtoKw] = identity
_solve_27: Callable[[ProtoKw], Callable[[], None]] = identity  # type: ignore[assignment]
_solve_28: Callable[[ProtoXDefault], Callable[[], None]] = identity
_solve_29: Callable[[ProtoXDefault], Callable[[int], None]] = identity
_solve_30: Callable[[ProtoArgsKwargs], ProtoArgsKwargs] = identity
_solve_31: Callable[[ProtoArgsKwargs], Callable[[int, int], None]] = identity
_solve_32: Callable[[ProtoArgsKwargs], Callable[[str], None]] = identity  # type: ignore[assignment]
# From the parameters after the positional ones before it
_solve_33: Callable[[Callable[[str], bool]], Callable[[int, str], bool]] = add_int
_solve_34: Callable[[Callable[[], bool]], Callable[[int], bool]] = add_int
_solve_35: Callable[[Callable[[str], bool]], Callable[[str, int], bool]] = add_int  # type: ignore[assignment]
_solve_36: Callable[[Callable[[str], bool]], Callable[[str], bool]] = add_int  # type: ignore[assignment]
_solve_37: Callable[[Callable[..., bool]], Callable[[int, str], bool]] = add_int
_solve_38: Callable[[Callable[..., bool]], Callable[[str], bool]] = add_int  # type: ignore[assignment]
_solve_39: Callable[[Callable[..., bool]], Callable[[], bool]] = add_int  # type: ignore[assignment]
_solve_40: Callable[[ProtoY], ProtoPosY] = add_int
_solve_41: Callable[[ProtoY], ProtoTwo] = add_int  # type: ignore[assignment]
_solve_42: Callable[[Callable[[int, str], bool]], Callable[[str], bool]] = remove_int
_solve_43: Callable[[Callable[[int], bool]], Callable[[], bool]] = remove_int
_solve_44: Callable[[Callable[[object, str], bool]], Callable[[str], bool]] = remove_int
_solve_45: Callable[[Callable[[], bool]], Callable[[], bool]] = remove_int  # type: ignore[assignment]
_solve_46: Callable[[Callable[[str], bool]], Callable[[], bool]] = remove_int  # type: ignore[assignment]
_solve_47: Callable[[Callable[..., bool]], Callable[[str], bool]] = remove_int
_solve_48: Callable[[ProtoTwo], ProtoY] = remove_int
_solve_49: Callable[[ProtoTwo], Callable[[str], None]] = remove_int
_solve_50: Callable[[ProtoKw], ProtoKw] = remove_int  # type: ignore[assignment]
_solve_51: Callable[[ProtoXDefault], Callable[[], None]] = remove_int
_solve_52: Callable[[ProtoArgsKwargs], ProtoArgsKwargs] = remove_int
# As `*args: P.args, **kwargs: P.kwargs`
_solve_53: Callable[[Callable[[int, str], bool], int, str], bool] = call
_solve_54: Callable[[Callable[[int, str], bool], int], bool] = call  # type: ignore[assignment]
_solve_55: Callable[[Callable[[], bool]], bool] = call
_solve_56: Callable[[Callable[[int], bool], bool], bool] = call
_solve_57: Callable[[Callable[[bool], bool], int], bool] = call  # type: ignore[assignment]
_solve_58: Callable[[Callable[[int, str], bool], int, str], str] = call  # type: ignore[assignment]
_solve_59: Callable[[ProtoY], ProtoPosY] = as_x
_solve_60: Callable[[ProtoY], Callable[[int, str], None]] = as_x
_solve_61: Callable[[ProtoY], Callable[[str], None]] = as_x  # type: ignore[assignment]
# From the args of a generic
_solve_62: Callable[[Callable[[int, str], None]], Box[int, str]] = wrap
_solve_63: Callable[[Callable[[int, str], None]], Box[str, int]] = wrap  # type: ignore[assignment]
_solve_64: Callable[[Box[int, str]], Callable[[int, str], None]] = unwrap
_solve_65: Callable[[Box[int, str]], Callable[[int], None]] = unwrap  # type: ignore[assignment]
_solve_66: Callable[[Box[...]], Callable[[int], None]] = unwrap
# As is the class of a generic, by what it is constructed from
_solve_67: Callable[[Callable[[int, str], None]], Init[int, str]] = Init
_solve_68: Callable[[Callable[[int, str], None]], Init[str, int]] = Init  # type: ignore[assignment]
_solve_69: Callable[[Callable[[int, str], None]], Init[int, str]] = Init[int, str]
_solve_70: Callable[[Callable[[int], None]], Init[int, str]] = Init[int, str]  # type: ignore[assignment]
_solve_71: Callable[[int, str], InitArgs[int, str]] = InitArgs
_solve_72: Callable[[], InitArgs[[]]] = InitArgs
_solve_73: Callable[[int, str], InitArgs[int]] = InitArgs  # type: ignore[assignment]
_solve_74: Callable[[int, str], InitArgs[int, str]] = InitArgs[int, str]
_solve_75: Callable[[int], InitArgs[int, str]] = InitArgs[int, str]  # type: ignore[assignment]
# See DISAGREE_NAMED above
_solve_76: Callable[[ProtoY], ProtoTwo] = as_x
# See DISAGREE_SOLVE below
_solve_77: Callable[[Callable[[int], None], Callable[[int, str], None]], Callable[[int], None]] = pair

DISAGREE_SOLVE = pytest.mark.xfail(
    reason="DISAGREE: mypy solves a `ParamSpec` from the first of the callables that it is the parameters of. It has "
    "to be the parameters of all of them, and nothing takes both one and two arguments, so this is `False`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (identity, Callable[[Callable[[int, str], bool]], Callable[[int, str], bool]], True),
        (identity, Callable[[Callable[[int, str], bool]], Callable[[int], bool]], False),
        (identity, Callable[[Callable[[], bool]], Callable[[], bool]], True),
        (identity, Callable[[Callable[[int, str], bool]], Callable[[int, str], int]], True),
        (identity, Callable[[Callable[[int, str], bool]], Callable[[int, str], str]], False),
        (old, Callable[[Callable[[int, str], bool]], Callable[[int, str], bool]], True),
        (old, Callable[[Callable[[int, str], bool]], Callable[[int], bool]], False),
        (identity, Callable[[Callable[[int], bool]], Callable[[bool], bool]], True),
        (identity, Callable[[Callable[[bool], bool]], Callable[[int], bool]], False),
        (identity, Callable[[Callable[..., bool]], Callable[..., bool]], True),
        (identity, Callable[[Callable[..., bool]], Callable[[int], bool]], True),
        (identity, Callable[[Callable[[int], bool]], Callable[..., bool]], True),
        (make, Callable[[], Callable[[int], None]], True),
        (make, Callable[[], Callable[..., None]], True),
        (take, Callable[[Callable[[int], None]], None], True),
        (take, Callable[[Callable[..., None]], None], True),
        (take, Callable[[int], None], False),
        (pair, Callable[[Callable[[int], None], Callable[[int], None]], Callable[[int], None]], True),
        (pair, Callable[[Callable[[int], None], Callable[[str], None]], Callable[[int], None]], False),
        (pair, Callable[[Callable[[int], None], Callable[[bool], None]], Callable[[bool], None]], True),
        (pair, Callable[[Callable[[int], None], Callable[[bool], None]], Callable[[int], None]], False),
        (pair, Callable[[Callable[[int], None], Callable[..., None]], Callable[[int], None]], True),
        (identity, Callable[[ProtoTwo], ProtoTwo], True),
        (identity, Callable[[ProtoTwo], Callable[[int, str], None]], True),
        (identity, Callable[[Callable[[int, str], None]], ProtoTwo], False),
        (identity, Callable[[ProtoKw], ProtoKw], True),
        (identity, Callable[[ProtoKw], Callable[[], None]], False),
        (identity, Callable[[ProtoXDefault], Callable[[], None]], True),
        (identity, Callable[[ProtoXDefault], Callable[[int], None]], True),
        (identity, Callable[[ProtoArgsKwargs], ProtoArgsKwargs], True),
        (identity, Callable[[ProtoArgsKwargs], Callable[[int, int], None]], True),
        (identity, Callable[[ProtoArgsKwargs], Callable[[str], None]], False),
        (add_int, Callable[[Callable[[str], bool]], Callable[[int, str], bool]], True),
        (add_int, Callable[[Callable[[], bool]], Callable[[int], bool]], True),
        (add_int, Callable[[Callable[[str], bool]], Callable[[str, int], bool]], False),
        (add_int, Callable[[Callable[[str], bool]], Callable[[str], bool]], False),
        (add_int, Callable[[Callable[..., bool]], Callable[[int, str], bool]], True),
        (add_int, Callable[[Callable[..., bool]], Callable[[str], bool]], False),
        (add_int, Callable[[Callable[..., bool]], Callable[[], bool]], False),
        (add_int, Callable[[ProtoY], ProtoPosY], True),
        (add_int, Callable[[ProtoY], ProtoTwo], False),
        (remove_int, Callable[[Callable[[int, str], bool]], Callable[[str], bool]], True),
        (remove_int, Callable[[Callable[[int], bool]], Callable[[], bool]], True),
        (remove_int, Callable[[Callable[[object, str], bool]], Callable[[str], bool]], True),
        (remove_int, Callable[[Callable[[], bool]], Callable[[], bool]], False),
        (remove_int, Callable[[Callable[[str], bool]], Callable[[], bool]], False),
        (remove_int, Callable[[Callable[..., bool]], Callable[[str], bool]], True),
        (remove_int, Callable[[ProtoTwo], ProtoY], True),
        (remove_int, Callable[[ProtoTwo], Callable[[str], None]], True),
        (remove_int, Callable[[ProtoKw], ProtoKw], False),
        (remove_int, Callable[[ProtoXDefault], Callable[[], None]], True),
        (remove_int, Callable[[ProtoArgsKwargs], ProtoArgsKwargs], True),
        (call, Callable[[Callable[[int, str], bool], int, str], bool], True),
        (call, Callable[[Callable[[int, str], bool], int], bool], False),
        (call, Callable[[Callable[[], bool]], bool], True),
        (call, Callable[[Callable[[int], bool], bool], bool], True),
        (call, Callable[[Callable[[bool], bool], int], bool], False),
        (call, Callable[[Callable[[int, str], bool], int, str], str], False),
        (as_x, Callable[[ProtoY], ProtoPosY], True),
        (as_x, Callable[[ProtoY], Callable[[int, str], None]], True),
        (as_x, Callable[[ProtoY], Callable[[str], None]], False),
        (wrap, Callable[[Callable[[int, str], None]], Box[int, str]], True),
        (wrap, Callable[[Callable[[int, str], None]], Box[str, int]], False),
        (unwrap, Callable[[Box[int, str]], Callable[[int, str], None]], True),
        (unwrap, Callable[[Box[int, str]], Callable[[int], None]], False),
        (unwrap, "Callable[[Box[...]], Callable[[int], None]]", True),
        (type[Init], Callable[[Callable[[int, str], None]], Init[int, str]], True),
        (type[Init], Callable[[Callable[[int, str], None]], Init[str, int]], False),
        (type[Init[int, str]], Callable[[Callable[[int, str], None]], Init[int, str]], True),
        (type[Init[int, str]], Callable[[Callable[[int], None]], Init[int, str]], False),
        (type[InitArgs], Callable[[int, str], InitArgs[int, str]], True),
        (type[InitArgs], Callable[[], InitArgs[[]]], True),
        (type[InitArgs], Callable[[int, str], InitArgs[int]], False),
        (type[InitArgs[int, str]], Callable[[int, str], InitArgs[int, str]], True),
        (type[InitArgs[int, str]], Callable[[int], InitArgs[int, str]], False),
        pytest.param(as_x, Callable[[ProtoY], ProtoTwo], True, marks=DISAGREE_NAMED),
        pytest.param(
            pair,
            Callable[[Callable[[int], None], Callable[[int, str], None]], Callable[[int], None]],
            True,
            marks=DISAGREE_SOLVE,
        ),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_solve_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, evaluate(a), evaluate(b))
    assert (actual is None) == expected, repr(actual)


Int = m.ClassName("builtins->int")
Str = m.ClassName("builtins->str")
Bool = m.ClassName("builtins->bool")
Object = m.ClassName("builtins->object")
NoneType = m.ClassName("builtins->NoneType")
T = m.TypeVar(name="T", index=0, at=m.ClassName("A"), bound=m.Intersection.make(), variance=m.Variance.INVARIANT)
Vs = m.TypeVarTuple(name="Vs", index=0, at=m.ClassName("A"))
Ps = m.ParamSpec(name="Ps", index=0, at=m.ClassName("A"))
Qs = m.ParamSpec(name="Qs", index=0, at=m.FnName("f"))


def params(*ts: m.MetaType) -> m.Params:
    return m.Params(positional=tuple(m.Param(None, t) for t in ts))


def concatenate(*ts: m.MetaType, spec: m.ParamSpec) -> m.Concatenate:
    return m.Concatenate(positional=tuple(m.Param(None, t) for t in ts), spec=spec)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        # They are the type of the arguments of a call, which those of `a` have to be those of `b` too
        ("[int]", "[int]", True),
        ("[int]", "[object]", True),
        ("[object]", "[int]", False),
        ("[int]", "[int, str]", False),
        ("[int, str]", "[int]", False),
        ("[]", "[]", True),
        ("[int, int]", "[*tuple[int, ...]]", True),
        ("[*tuple[int, ...]]", "[int, int]", False),
        # `...` is compatible with all of them
        ("[int]", "...", True),
        ("...", "[int]", True),
        ("Concatenate[int, ...]", "[int, str]", True),
        ("Concatenate[int, ...]", "[str]", False),
        ("Concatenate[int, ...]", "Concatenate[object, ...]", True),
        ("Concatenate[object, ...]", "Concatenate[int, ...]", False),
        # Whatever `P` is, it is the same on both sides
        ("P", "P", True),
        ("P", "Q", False),
        ("Concatenate[int, P]", "Concatenate[object, P]", True),
        ("Concatenate[object, P]", "Concatenate[int, P]", False),
        ("Concatenate[int, P]", "P", False),
        ("P", "[int]", False),
        ("[int]", "P", False),
        ("P", "...", True),
        ("...", "P", True),
    ],
)
def test_issubtype_params(a: str, b: str, expected: bool) -> None:
    r, _ = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    s = runtime.Scope(at=m.ClassName("Same"))
    a_callable, b_callable = (runtime.convert_and_add(r, s, eval(f"Callable[{t}, None]")) for t in (a, b))
    assert isinstance(a_callable, m.Callable) and isinstance(b_callable, m.Callable)
    actual = subtype.issubtype(r, a_callable.parameters, b_callable.parameters)
    assert (actual is None) == expected, repr(actual)
    # A callable is contravariant in them
    actual = subtype.issubtype(r, b_callable, a_callable)
    assert (actual is None) == expected, repr(actual)


def test_align() -> None:
    unsolved = solve.UnsolvedParams(name="Ps", index=0, at=m.FnName("f"))

    def f(
        a: m.Params | m.Concatenate,
        b: m.Params | m.Concatenate,
    ) -> tuple[list[tuple[m.MetaType, m.MetaType]] | None, list[tuple[m.MetaType, m.MetaType]]]:
        solver = solve.BoundsSolver()
        pairs = align.align_params(solver, a, b)
        return None if isinstance(pairs, m.NotIsSubType) else pairs, solver.bounds

    # What is left after the positional ones before a `ParamSpec` that is being solved for is a bound of it
    assert f(concatenate(Int, spec=unsolved), params(Object, Str)) == (
        [(Int, Object)],
        [(params(Str), concatenate(spec=unsolved))],
    )
    assert f(params(Object, Str), concatenate(Int, spec=unsolved)) == (
        [(Object, Int)],
        [(concatenate(spec=unsolved), params(Str))],
    )
    assert f(concatenate(Int, spec=unsolved), concatenate(Object, Str, spec=Ps)) == (
        [(Int, Object)],
        [(concatenate(Str, spec=Ps), concatenate(spec=unsolved))],
    )
    # `...` is compatible with those before it too, which no parameters are not
    assert f(concatenate(Int, Str, spec=unsolved), constants.ANY_PARAMS) == (
        [],
        [(constants.ANY_PARAMS, concatenate(spec=unsolved))],
    )
    assert f(concatenate(Int, spec=unsolved), params()) == (None, [])
    assert f(params(), concatenate(Int, spec=unsolved)) == (None, [])
    # One that is not being solved for is only itself
    assert f(concatenate(Int, spec=Ps), concatenate(Object, spec=Ps)) == ([(Int, Object)], [])
    assert f(concatenate(Int, spec=Ps), concatenate(Object, spec=Qs)) == (None, [])
    assert f(concatenate(Int, spec=Ps), params(Object, Str)) == (None, [])


def test_issubtype_params_other() -> None:
    r, s = helpers.registry(builtins.int, builtins.object)
    for other in (Int, m.Tuple.make((Int,)), m.Callable(parameters=params(Int), returns=Int)):
        assert subtype.issubtype(r, params(Int), other) is not None
        assert subtype.issubtype(r, other, params(Int)) is not None
    assert subtype.issubtype(r, params(Int), Object) is None
    assert subtype.issubtype(r, params(Int), m.Any()) is None
    assert subtype.issubtype(r, m.Any(), params(Int)) is None
    assert subtype.issubtype(r, constants.NEVER, params(Int)) is None


def test_walk() -> None:
    def swap(old: m.ParamSpec, new: m.ParamSpec | m.MetaType) -> m.Params | m.Concatenate:
        return m.walk(
            m.Callable(parameters=concatenate(Int, spec=old), returns=Int), lambda u: new if u == old else u
        ).parameters

    # What a `ParamSpec` is swapped for comes after the parameters before it, however they are passed
    assert swap(Ps, params(Str)) == params(Int, Str)
    assert swap(Ps, params()) == params(Int)
    assert swap(Ps, constants.ANY_PARAMS) == align.prepend(constants.ANY_PARAMS, Int)
    assert swap(Ps, concatenate(Str, spec=Qs)) == concatenate(Int, Str, spec=Qs)
    assert swap(Ps, Qs) == concatenate(Int, spec=Qs)
    named = m.Params(
        positional=(m.Param("a", Str),),
        either=(m.Param("b", Str, has_default=True),),
        args=m.Tuple.make((), Bool),
        keyword=(m.Param("c", Str),),
        kwargs=Bool,
    )
    assert swap(Ps, named) == m.Params(
        positional=(m.Param(None, Int), m.Param("a", Str)),
        either=(m.Param("b", Str, has_default=True),),
        args=m.Tuple.make((), Bool),
        keyword=(m.Param("c", Str),),
        kwargs=Bool,
    )

    # Wherever it is, including in its own default
    def swap_arg(new: m.ParamSpec | m.MetaType) -> m.MetaType:
        return m.walk(box(concatenate(spec=Ps)), lambda u: new if u == Ps else u)

    def box(arg: m.MetaType) -> m.MetaType:
        return m.Specialized(m.ClassName("A"), m.Tuple.make((arg,)))

    assert swap_arg(params(Str)) == box(params(Str))
    assert swap_arg(Qs) == box(concatenate(spec=Qs))
    assert swap_arg(concatenate(Int, spec=Qs)) == box(concatenate(Int, spec=Qs))
    assert m.walk(m.ParamSpec("Qs", 0, m.FnName("f"), default=params(T)), lambda u: Int if u == T else u) == (
        m.ParamSpec("Qs", 0, m.FnName("f"), default=params(Int))
    )
    with pytest.raises(errors.SlyPyError, match="Cannot use builtins->str as parameters"):
        swap(Ps, Str)


@pytest.mark.parametrize(
    "type_vars, args, expected",
    [
        # It is one arg, which is all of the parameters
        ((Ps,), (params(Int, Str),), (params(Int, Str),)),
        ((Ps,), (params(),), (params(),)),
        ((Ps,), (constants.ANY_PARAMS,), (constants.ANY_PARAMS,)),
        ((Ps,), (concatenate(spec=Qs),), (concatenate(spec=Qs),)),
        ((Ps,), (), (m.Error("Wrong number of TypeVar args"),)),
        ((Ps,), (params(Int), params(Str)), (m.Error("Wrong number of TypeVar args"),)),
        # Along with the other type vars
        ((T, Ps), (Int, params(Str)), (Int, params(Str))),
        ((T, Ps), (Int,), (m.Error("Wrong number of TypeVar args"),)),
        ((T, Ps, Vs), (Int, params(Str), Bool, Int), (Int, params(Str), m.Tuple.make((Bool, Int)))),
        ((Vs, Ps), (Bool, Int, params(Str)), (m.Tuple.make((Bool, Int)), params(Str))),
        ((Vs, Ps), (params(Str),), (m.Tuple.make(()), params(Str))),
    ],
    ids=helpers.id_repr,
)
def test_bind(
    type_vars: tuple[m.TypeVar | m.TypeVarTuple | m.ParamSpec, ...],
    args: tuple[m.MetaType, ...],
    expected: tuple[m.MetaType, ...],
) -> None:
    assert align.align_type_vars(type_vars, m.Tuple.make(args)) == expected


def test_variance() -> None:
    r, s = helpers.registry(builtins.int, builtins.object, builtins.NoneType)
    # Even where all that mentions it is covariant, or contravariant
    box = runtime.assert_name_class(runtime.convert_and_add(r, s, Box))
    assert variance.infer_variances(r, box) == (m.Variance.INVARIANT,)
    proto = runtime.assert_name_protocol(runtime.convert_and_add(r, s, ProtoP))
    assert variance.infer_variances(r, proto) == (m.Variance.INVARIANT,)
    # A type var is covariant in what it is returned by, as it is not one of the parameters
    pre = runtime.assert_name_class(runtime.convert_and_add(r, s, Pre))
    assert variance.infer_variances(r, pre) == (m.Variance.INVARIANT, m.Variance.INVARIANT)


class VarianceTakes[T]:
    def get(self) -> Callable[[T], None]: ...  # type: ignore[empty-body]


class VarianceReturns[T]:
    def get(self) -> Callable[[], T]: ...  # type: ignore[empty-body]


class VarianceArg[T]:
    def get(self) -> Box[T]: ...  # type: ignore[empty-body]


class VarianceArgProtocol[T]:
    def get(self) -> ProtoP[T]: ...  # type: ignore[empty-body]


def test_variance_of_parameters() -> None:
    r, s = helpers.registry(builtins.int, builtins.object, builtins.NoneType)
    for cls, expected in [
        (VarianceTakes, m.Variance.CONTRAVARIANT),
        (VarianceReturns, m.Variance.COVARIANT),
        # A type var in parameters that are the arg of a generic is invariant, as a `ParamSpec` is
        (VarianceArg, m.Variance.INVARIANT),
        (VarianceArgProtocol, m.Variance.INVARIANT),
    ]:
        name = runtime.assert_name_class(runtime.convert_and_add(r, s, cls))
        assert variance.infer_variances(r, name) == (expected,)


def test_convert() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)

    name = runtime.assert_name_class(runtime.convert_and_add(r, s, Pre))
    cls = r.get(name)
    t = m.TypeVar(name="T", index=0, at=name, bound=Object, variance=m.Variance.INFER_VARIANCE)
    p = m.ParamSpec(name="P", index=0, at=name)
    assert cls.type_vars == (t, p)
    assert cls.fields == (m.Field("first", t), m.Field("f", m.Callable(parameters=concatenate(spec=p), returns=t)))

    # `Generic[P]` is the same as `[**P]`
    name_old = runtime.assert_name_class(runtime.convert_and_add(r, s, Old))
    p_old = m.ParamSpec(name="POld", index=0, at=name_old)
    assert r.get(name_old).type_vars == (p_old,)
    assert r.get(name_old).fields == (m.Field("f", m.Callable(parameters=concatenate(spec=p_old), returns=NoneType)),)

    # What it is specialized as is `m.Params`, however they are written
    box = m.ClassName(f"{__name__}->Box")
    for a, bound in [
        (Box[int, str], params(Int, Str)),
        (Box[[int, str]], params(Int, Str)),
        (Box[[]], params()),
        ("Box[...]", constants.ANY_PARAMS),
        ("Box[Concatenate[int, ...]]", align.prepend(constants.ANY_PARAMS, Int)),
    ]:
        assert runtime.convert_and_add(r, s, evaluate(a)) == m.Specialized(box, m.Tuple.make((bound,)))
    assert runtime.convert_and_add(r, s, Pre[int, [str]]) == m.Specialized(name, m.Tuple.make((Int, params(Str))))
    in_same = runtime.Scope(at=m.ClassName("Same"))
    p_same = m.ParamSpec(name="P", index=0, at=m.ClassName("Same"))
    # Or a `m.Concatenate`, when they end with a `ParamSpec`
    for a, concatenated in [
        ("Box[P]", concatenate(spec=p_same)),
        ("Box[Concatenate[int, P]]", concatenate(Int, spec=p_same)),
        ("Box[Concatenate[int, str, P]]", concatenate(Int, Str, spec=p_same)),
    ]:
        assert runtime.convert_and_add(r, in_same, evaluate(a)) == m.Specialized(box, m.Tuple.make((concatenated,)))

    # Its default is `m.Params` too
    name_default = runtime.assert_name_class(runtime.convert_and_add(r, s, Default))
    assert r.get(name_default).type_vars == (m.ParamSpec("P", 0, name_default, default=params(Int, Str)),)
    name_default_any = runtime.assert_name_class(runtime.convert_and_add(r, s, DefaultAny))
    assert r.get(name_default_any).type_vars == (m.ParamSpec("P", 0, name_default_any, default=constants.ANY_PARAMS),)

    # A function has it as one of its type vars, in the order that they are declared
    name_fn = runtime.assert_name_fn(runtime.convert_and_add(r, s, add_int))
    fn = r.get(name_fn)
    p_fn = m.ParamSpec(name="P", index=0, at=name_fn)
    r_fn = m.TypeVar(name="R", index=0, at=name_fn, bound=Object, variance=m.Variance.INFER_VARIANCE)
    assert fn.type_vars == (p_fn, r_fn)
    assert fn.parameters == m.Params(
        either=(m.Param("f", m.Callable(parameters=concatenate(spec=p_fn), returns=r_fn)),)
    )
    assert fn.returns == m.Callable(parameters=concatenate(Int, spec=p_fn), returns=r_fn)

    # `*args: P.args, **kwargs: P.kwargs` is `P`, and all that is before it is positional-only
    for proto, positional in [
        (ProtoP, (m.Param("self", m.Unknown()),)),
        (ProtoIntP, (m.Param("self", m.Unknown()), m.Param("x", Int))),
        (ProtoXP, (m.Param("self", m.Unknown()), m.Param("x", Int))),
    ]:
        name_proto = runtime.assert_name_protocol(runtime.convert_and_add(r, s, proto))
        name_f = m.FnName(f"{name_proto.absolute_name}.__call__")
        p_proto = m.ParamSpec(name="P", index=0, at=name_proto)
        assert r.get(name_f) == m.Callable(
            name=name_f,
            parameters=m.Concatenate(positional=positional, spec=p_proto),
            returns=NoneType,
        )
    name_call = runtime.assert_name_fn(runtime.convert_and_add(r, s, call))
    p_call = m.ParamSpec(name="P", index=0, at=name_call)
    r_call = m.TypeVar(name="R", index=0, at=name_call, bound=Object, variance=m.Variance.INFER_VARIANCE)
    assert r.get(name_call).parameters == m.Concatenate(
        positional=(m.Param("f", m.Callable(parameters=concatenate(spec=p_call), returns=r_call)),),
        spec=p_call,
    )


def only_args(*args: POld.args) -> None: ...  # type: ignore[valid-type]


def only_kwargs(**kwargs: POld.kwargs) -> None: ...  # type: ignore[valid-type]


def other_kwargs(*args: POld.args, **kwargs: P.kwargs) -> None: ...  # type: ignore[valid-type]


def keyword_between(*args: POld.args, k: int, **kwargs: POld.kwargs) -> None: ...  # type: ignore[valid-type]


def args_as_parameter(x: POld.args) -> None: ...  # type: ignore[valid-type]


@pytest.mark.parametrize(
    "t, expected",
    [
        ("P", "is only valid as the parameters of a Callable, or as a type arg"),
        ("tuple[P]", "is only valid as the parameters of a Callable, or as a type arg"),
        ("Callable[[int, P], None]", "is only valid as the parameters of a Callable, or as a type arg"),
        ("P.args", "is only valid as \\*args: P.args, \\*\\*kwargs: P.kwargs"),
        ("tuple[P.kwargs]", "is only valid as \\*args: P.args, \\*\\*kwargs: P.kwargs"),
        (args_as_parameter, "is only valid as \\*args: P.args, \\*\\*kwargs: P.kwargs"),
        (only_args, "has to take both of \\*args: P.args, \\*\\*kwargs: P.kwargs, and no keywords"),
        (only_kwargs, "has to take both of \\*args: P.args, \\*\\*kwargs: P.kwargs, and no keywords"),
        (other_kwargs, "has to take both of \\*args: P.args, \\*\\*kwargs: P.kwargs, and no keywords"),
        (keyword_between, "has to take both of \\*args: P.args, \\*\\*kwargs: P.kwargs, and no keywords"),
    ],
    ids=helpers.id_repr,
)
def test_convert_invalid(t: object, expected: str) -> None:
    r, _ = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    with pytest.raises(errors.SlyPyError, match=expected):
        runtime.convert_and_add(r, runtime.Scope(at=m.FnName("f")), evaluate(t))


def test_convert_no_scope() -> None:
    # Outside of a class or function, there is nothing for it to be one of the type vars of
    r, s = helpers.registry(builtins.int, builtins.NoneType)
    with pytest.raises(errors.SlyPyError, match="No name to attach TypeVar to"):
        runtime.convert_and_add(r, s, evaluate("Callable[P, None]"))


def test_specialize_invalid() -> None:
    # `typing` only checks that the arg of a `ParamSpec` is parameters when it is the only type var
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    with pytest.raises(errors.SlyPyError, match="Cannot use builtins->str as parameters"):
        helpers.issubtype_attr(r, s, Pre[int, str], "f", Callable[[str], int])  # type: ignore[misc]
    assert helpers.issubtype_attr(r, s, Pre[int, [str]], "f", Callable[[str], int]) is None
