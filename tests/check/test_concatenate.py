"""`Concatenate[int, ...]` is the parameters of a callable that takes an `int` first, and then anything else.

It is `m.Params` that are positional-only, then `*args: Any, **kwargs: Any`. Like `...` on its own, that is
compatible with any parameters, in both directions.

A `def` that takes `*args: Any, **kwargs: Any` is the same: whatever else it takes is known, the rest could be whatever
else the other one takes. It has to be both of them, `*args: Any` on its own is any number of positional arguments.
"""

from __future__ import annotations
from typing import Any, Callable, Concatenate, ParamSpec, Protocol, cast

import pytest
from slypy.typeshed import builtins
from tests import helpers

P = ParamSpec("P")


class ProtoArgs(Protocol):
    def __call__(self, x: int, y: str) -> None: ...


class ProtoPos(Protocol):
    def __call__(self, x: int, /) -> None: ...


class ProtoKw(Protocol):
    def __call__(self, *, x: int) -> None: ...


class ProtoKwargs(Protocol):
    def __call__(self, x: int, /, *args: str, **kwargs: str) -> None: ...


def two(x: int, y: str) -> None: ...


def none() -> None: ...


def one_str(x: str) -> None: ...


def kw_only(*, x: int) -> None: ...


def var(*args: int) -> None: ...


def var_kw(x: int, **kwargs: str) -> None: ...


def kw_str(*, k: str) -> None: ...


def kw_int(*, k: int) -> None: ...


def y_then_x(y: str, x: int) -> None: ...


def x_default(x: int = 0) -> None: ...


class AnyArgs(Protocol):
    def __call__(self, *args: Any, **kwargs: Any) -> None: ...


class IntThenAny(Protocol):
    def __call__(self, x: int, /, *args: Any, **kwargs: Any) -> None: ...


class XThenAny(Protocol):
    def __call__(self, x: int, *args: Any, **kwargs: Any) -> None: ...


class AnyThenKw(Protocol):
    def __call__(self, *args: Any, k: str, **kwargs: Any) -> None: ...


class AnyThenKwDefault(Protocol):
    def __call__(self, *args: Any, k: str = "", **kwargs: Any) -> None: ...


class OnlyArgs(Protocol):
    def __call__(self, *args: Any) -> None: ...


class OnlyKwargs(Protocol):
    def __call__(self, **kwargs: Any) -> None: ...


# result: b = a
# What takes the same first, positionally, can be called with anything after it
_concatenate_1: Callable[Concatenate[int, ...], None] = two
_concatenate_2: Callable[Concatenate[int, ...], None] = var
_concatenate_3: Callable[Concatenate[int, ...], None] = var_kw
_concatenate_4: Callable[Concatenate[int, ...], None] = cast(ProtoArgs, None)
_concatenate_5: Callable[Concatenate[int, ...], None] = cast(ProtoPos, None)
_concatenate_6: Callable[Concatenate[int, ...], None] = cast(ProtoKwargs, None)
_concatenate_7: Callable[Concatenate[int, ...], None] = cast(Callable[..., None], None)
_concatenate_8: Callable[Concatenate[int, ...], None] = cast(Callable[[*tuple[int, ...]], None], None)
_concatenate_9: Callable[Concatenate[int, ...], None] = none  # type: ignore[assignment]
_concatenate_10: Callable[Concatenate[int, ...], None] = one_str  # type: ignore[assignment]
_concatenate_11: Callable[Concatenate[int, ...], None] = kw_only  # type: ignore[assignment]
_concatenate_12: Callable[Concatenate[int, ...], None] = cast(ProtoKw, None)  # type: ignore[assignment]
_concatenate_13: Callable[Concatenate[int, str, ...], None] = two
_concatenate_14: Callable[Concatenate[int, int, ...], None] = two  # type: ignore[assignment]
_concatenate_15: Callable[Concatenate[int, str, bool, ...], None] = two  # type: ignore[assignment]
_concatenate_16: Callable[Concatenate[int, str, ...], None] = cast(ProtoPos, None)  # type: ignore[assignment]
# It takes anything after what it takes first, which a caller has to pass positionally
_concatenate_17: Callable[[int], None] = cast(Callable[Concatenate[int, ...], None], None)
_concatenate_18: Callable[[int, str], None] = cast(Callable[Concatenate[int, ...], None], None)
_concatenate_19: ProtoPos = cast(Callable[Concatenate[int, ...], None], None)
_concatenate_20: ProtoKwargs = cast(Callable[Concatenate[int, ...], None], None)
_concatenate_21: Callable[..., None] = cast(Callable[Concatenate[int, ...], None], None)
_concatenate_22: Callable[[], None] = cast(Callable[Concatenate[int, ...], None], None)  # type: ignore[assignment]
_concatenate_23: Callable[[str], None] = cast(Callable[Concatenate[int, ...], None], None)  # type: ignore[assignment]
_concatenate_24: ProtoArgs = cast(Callable[Concatenate[int, ...], None], None)  # type: ignore[assignment]
_concatenate_25: ProtoKw = cast(Callable[Concatenate[int, ...], None], None)  # type: ignore[assignment]
_concatenate_26: Callable[[*tuple[int, ...]], None] = cast(Callable[Concatenate[int, ...], None], None)  # type: ignore[assignment]
# Both of them
_concatenate_27: Callable[Concatenate[int, ...], None] = cast(Callable[Concatenate[int, str, ...], None], None)
_concatenate_28: Callable[Concatenate[int, str, ...], None] = cast(Callable[Concatenate[int, ...], None], None)
_concatenate_29: Callable[Concatenate[bool, ...], None] = cast(Callable[Concatenate[int, ...], None], None)
_concatenate_30: Callable[Concatenate[int, ...], None] = cast(Callable[Concatenate[bool, ...], None], None)  # type: ignore[assignment]
_concatenate_31: Callable[Concatenate[int, ...], None] = cast(Callable[Concatenate[str, ...], None], None)  # type: ignore[assignment]
_concatenate_32: Callable[Concatenate[int, ...], int] = cast(Callable[Concatenate[int, ...], str], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (two, Callable[Concatenate[int, ...], None], True),
        (var, Callable[Concatenate[int, ...], None], True),
        (var_kw, Callable[Concatenate[int, ...], None], True),
        (ProtoArgs, Callable[Concatenate[int, ...], None], True),
        (ProtoPos, Callable[Concatenate[int, ...], None], True),
        (ProtoKwargs, Callable[Concatenate[int, ...], None], True),
        (Callable[..., None], Callable[Concatenate[int, ...], None], True),
        ("Callable[[*tuple[int, ...]], None]", Callable[Concatenate[int, ...], None], True),
        (none, Callable[Concatenate[int, ...], None], False),
        (one_str, Callable[Concatenate[int, ...], None], False),
        (kw_only, Callable[Concatenate[int, ...], None], False),
        (ProtoKw, Callable[Concatenate[int, ...], None], False),
        (two, Callable[Concatenate[int, str, ...], None], True),
        (two, Callable[Concatenate[int, int, ...], None], False),
        (two, Callable[Concatenate[int, str, bool, ...], None], False),
        (ProtoPos, Callable[Concatenate[int, str, ...], None], False),
        (Callable[Concatenate[int, ...], None], Callable[[int], None], True),
        (Callable[Concatenate[int, ...], None], Callable[[int, str], None], True),
        (Callable[Concatenate[int, ...], None], ProtoPos, True),
        (Callable[Concatenate[int, ...], None], ProtoKwargs, True),
        (Callable[Concatenate[int, ...], None], Callable[..., None], True),
        (Callable[Concatenate[int, ...], None], Callable[[], None], False),
        (Callable[Concatenate[int, ...], None], Callable[[str], None], False),
        (Callable[Concatenate[int, ...], None], ProtoArgs, False),
        (Callable[Concatenate[int, ...], None], ProtoKw, False),
        (Callable[Concatenate[int, ...], None], "Callable[[*tuple[int, ...]], None]", False),
        (Callable[Concatenate[int, str, ...], None], Callable[Concatenate[int, ...], None], True),
        (Callable[Concatenate[int, ...], None], Callable[Concatenate[int, str, ...], None], True),
        (Callable[Concatenate[int, ...], None], Callable[Concatenate[bool, ...], None], True),
        (Callable[Concatenate[bool, ...], None], Callable[Concatenate[int, ...], None], False),
        (Callable[Concatenate[str, ...], None], Callable[Concatenate[int, ...], None], False),
        (Callable[Concatenate[int, ...], str], Callable[Concatenate[int, ...], int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_concatenate_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    # A type is a `str` where mypy cannot have it as a value, as it has a `*` in it
    a, b = (eval(t) if isinstance(t, str) else t for t in (a, b))
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = a
# `*args: Any, **kwargs: Any` is `...`
_gradual_1: AnyArgs = two
_gradual_2: AnyArgs = kw_only
_gradual_3: AnyArgs = none
_gradual_4: AnyArgs = cast(Callable[..., None], None)
_gradual_5: Callable[..., None] = cast(AnyArgs, None)
_gradual_6: Callable[[int], None] = cast(AnyArgs, None)
_gradual_7: ProtoKw = cast(AnyArgs, None)
# Only when it is both of them
_gradual_8: OnlyArgs = kw_only  # type: ignore[assignment]
_gradual_9: OnlyKwargs = two  # type: ignore[assignment]
_gradual_10: AnyArgs = cast(OnlyArgs, None)
# With something positional-only before it, it is `Concatenate[int, ...]`
_gradual_11: IntThenAny = two
_gradual_12: IntThenAny = kw_only  # type: ignore[assignment]
_gradual_13: IntThenAny = one_str  # type: ignore[assignment]
_gradual_14: Callable[[], None] = cast(IntThenAny, None)  # type: ignore[assignment]
_gradual_15: Callable[Concatenate[int, ...], None] = cast(IntThenAny, None)
_gradual_16: IntThenAny = cast(Callable[Concatenate[int, ...], None], None)
_gradual_17: IntThenAny = cast(Callable[Concatenate[str, ...], None], None)  # type: ignore[assignment]
# What else it takes can be passed by name, so has to be taken by name
_gradual_18: XThenAny = two
_gradual_19: XThenAny = x_default
_gradual_20: XThenAny = cast(ProtoArgs, None)
_gradual_21: XThenAny = cast(ProtoPos, None)  # type: ignore[assignment]
_gradual_22: XThenAny = var  # type: ignore[assignment]
_gradual_23: XThenAny = y_then_x  # type: ignore[assignment]
_gradual_24: XThenAny = none  # type: ignore[assignment]
_gradual_25: XThenAny = one_str  # type: ignore[assignment]
_gradual_26: XThenAny = kw_only  # type: ignore[assignment]
_gradual_27: XThenAny = cast(IntThenAny, None)  # type: ignore[assignment]
_gradual_28: IntThenAny = cast(XThenAny, None)
_gradual_29: Callable[[int], None] = cast(XThenAny, None)
_gradual_30: ProtoKwargs = cast(XThenAny, None)  # type: ignore[assignment]
# A keyword that it takes has to be taken, and is only always passed when it has no default
_gradual_31: AnyThenKw = kw_only  # type: ignore[assignment]
_gradual_32: AnyThenKw = two  # type: ignore[assignment]
_gradual_33: AnyThenKw = kw_int  # type: ignore[assignment]
_gradual_34: AnyThenKwDefault = kw_str  # type: ignore[assignment]
_gradual_35: AnyThenKwDefault = cast(AnyThenKw, None)  # type: ignore[assignment]
_gradual_36: AnyThenKw = cast(AnyThenKwDefault, None)
# See DISAGREE_GRADUAL_KEYWORD below
_gradual_37: AnyThenKw = kw_str  # type: ignore[assignment]
_gradual_38: AnyThenKw = var_kw  # type: ignore[assignment]

DISAGREE_GRADUAL_KEYWORD = pytest.mark.xfail(
    reason="DISAGREE: mypy does not have `*args: Any, **kwargs: Any` as `...` when there is a keyword-only parameter "
    "between them. The typing spec does, with `(a: int, /, *args: Any, k: str, **kwargs: Any)` as its example, so "
    "these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (two, AnyArgs, True),
        (kw_only, AnyArgs, True),
        (none, AnyArgs, True),
        (Callable[..., None], AnyArgs, True),
        (AnyArgs, Callable[..., None], True),
        (AnyArgs, Callable[[int], None], True),
        (AnyArgs, ProtoKw, True),
        (kw_only, OnlyArgs, False),
        (two, OnlyKwargs, False),
        (OnlyArgs, AnyArgs, True),
        (two, IntThenAny, True),
        (kw_only, IntThenAny, False),
        (one_str, IntThenAny, False),
        (IntThenAny, Callable[[], None], False),
        (IntThenAny, Callable[Concatenate[int, ...], None], True),
        (Callable[Concatenate[int, ...], None], IntThenAny, True),
        (Callable[Concatenate[str, ...], None], IntThenAny, False),
        (two, XThenAny, True),
        (x_default, XThenAny, True),
        (ProtoArgs, XThenAny, True),
        (ProtoPos, XThenAny, False),
        (var, XThenAny, False),
        (y_then_x, XThenAny, False),
        (none, XThenAny, False),
        (one_str, XThenAny, False),
        (kw_only, XThenAny, False),
        (IntThenAny, XThenAny, False),
        (XThenAny, IntThenAny, True),
        (XThenAny, Callable[[int], None], True),
        (XThenAny, ProtoKwargs, False),
        (kw_only, AnyThenKw, False),
        (two, AnyThenKw, False),
        (kw_int, AnyThenKw, False),
        (kw_str, AnyThenKwDefault, False),
        (AnyThenKw, AnyThenKwDefault, False),
        (AnyThenKwDefault, AnyThenKw, True),
        pytest.param(kw_str, AnyThenKw, False, marks=DISAGREE_GRADUAL_KEYWORD),
        pytest.param(var_kw, AnyThenKw, False, marks=DISAGREE_GRADUAL_KEYWORD),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_gradual_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
