from __future__ import annotations
from typing import Callable, Protocol, cast
from slypy import metatypes as m

import pytest
from slypy.typeshed import builtins
from tests import helpers


Callable1 = Callable[[int], int]
Callable2 = Callable[[int, int], int]
CallableInt = Callable[[int], int]
CallableIntOrStr = Callable[[int | str], int]
CallableToInt = Callable[[], int]
CallableToIntOrStr = Callable[[], int | str]


class Callable2Name(Protocol):
    def __call__(self, a: int, b: int, /) -> int: ...


class Callable2NameDefault(Protocol):
    def __call__(self, a: int, b: int, c: int = 4, /) -> int: ...


class Callable2ab(Protocol):
    def __call__(self, a: int, b: int) -> int: ...


class Callable2bc(Protocol):
    def __call__(self, b: int, c: int) -> int: ...


class Callable1Kwargs(Protocol):
    def __call__(self, a: int, **kwargs: int) -> int: ...


class CallableKwargs(Protocol):
    def __call__(self, **kwargs: int) -> int: ...


class CallableKwargsName(Protocol):
    def __call__(self, *, a: int, **kwargs: int) -> int: ...


class CallableOptional(Protocol):
    def __call__(self, x: int, y: int = 1) -> int: ...


class CallableRequired(Protocol):
    def __call__(self, x: int) -> int: ...


class CallableArgs(Protocol):
    def __call__(self, *args: int) -> int: ...


class CallableTwoArgs(Protocol):
    def __call__(self, x: int, y: int) -> int: ...


class Callable2ba(Protocol):
    def __call__(self, b: int, a: int) -> int: ...


class CallableKwOnly(Protocol):
    def __call__(self, *, a: int) -> int: ...


class CallablePosOnly(Protocol):
    def __call__(self, x: int, /) -> int: ...


class CallablePosOrKw(Protocol):
    def __call__(self, x: int) -> int: ...


class CallableKwOnlyOpt(Protocol):
    def __call__(self, *, a: int = 1) -> int: ...


class CallableEmpty(Protocol):
    def __call__(self) -> int: ...


# Check everything aligns with mypy, TBH, I'm not totally confident mypy is correct
# result: b = cast(a, None)
_true_1: Callable2Name = cast(Callable2, None)
_true_2: Callable2 = cast(Callable2Name, None)
_false_3: Callable2ab = cast(Callable2bc, None)  # type: ignore[assignment]
_false_4: CallableKwargs = cast(Callable1Kwargs, None)  # type: ignore[assignment]
_false_5: Callable1Kwargs = cast(CallableKwargs, None)  # type: ignore[assignment]
_false_6: CallableKwargs = cast(CallableKwargsName, None)  # type: ignore[assignment]
_true_7: CallableKwargsName = cast(CallableKwargs, None)
_true_8: Callable2Name = cast(Callable2NameDefault, None)
_false_9: Callable2NameDefault = cast(Callable2Name, None)  # type: ignore[assignment]
_true_10: CallableToIntOrStr = cast(CallableToInt, None)
_false_11: CallableToInt = cast(CallableToIntOrStr, None)  # type: ignore[assignment]
_false_12: CallableIntOrStr = cast(CallableInt, None)  # type: ignore[assignment]
_true_13: CallableInt = cast(CallableIntOrStr, None)
_false_14: CallableOptional = cast(CallableRequired, None)  # type: ignore[assignment]
_true_15: CallableRequired = cast(CallableOptional, None)
_false_16: CallableTwoArgs = cast(CallableArgs, None)  # type: ignore[assignment]
_false_17: CallableArgs = cast(CallableTwoArgs, None)  # type: ignore[assignment]
_true_18: Callable2Name = cast(CallableArgs, None)
_false_19: Callable2ab = cast(Callable2ba, None)  # type: ignore[assignment]
_false_20: Callable2ba = cast(Callable2ab, None)  # type: ignore[assignment]
_true_21: CallableKwOnly = cast(CallableKwargs, None)
_false_22: CallableKwargs = cast(CallableKwOnly, None)  # type: ignore[assignment]
_false_23: CallablePosOrKw = cast(CallablePosOnly, None)  # type: ignore[assignment]
_true_24: CallablePosOnly = cast(CallablePosOrKw, None)
_true_25: CallableEmpty = cast(CallableKwOnlyOpt, None)
_false_26: CallableKwOnlyOpt = cast(CallableEmpty, None)  # type: ignore[assignment]
_false_37: Callable2 = cast(Callable1, None)  # type: ignore[assignment]
_false_38: Callable1 = cast(Callable2, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Callable1, Callable2, False),
        (Callable2, Callable1, False),
        (Callable2, Callable2Name, True),
        (Callable2Name, Callable2, True),
        (Callable2bc, Callable2ab, False),
        (Callable1Kwargs, CallableKwargs, False),
        (CallableKwargs, Callable1Kwargs, False),
        # Interesting cases:
        (CallableKwargsName, CallableKwargs, False),
        (CallableKwargs, CallableKwargsName, True),
        (Callable2NameDefault, Callable2Name, True),
        (Callable2Name, Callable2NameDefault, False),
        (CallableToInt, CallableToIntOrStr, True),
        (CallableToIntOrStr, CallableToInt, False),
        (CallableInt, CallableIntOrStr, False),
        (CallableIntOrStr, CallableInt, True),
        (CallableRequired, CallableOptional, False),
        (CallableOptional, CallableRequired, True),
        (CallableArgs, CallableTwoArgs, False),
        (CallableTwoArgs, CallableArgs, False),
        (CallableArgs, Callable2Name, True),
        (Callable2ba, Callable2ab, False),
        (Callable2ab, Callable2ba, False),
        (CallableKwargs, CallableKwOnly, True),
        (CallableKwOnly, CallableKwargs, False),
        (CallablePosOnly, CallablePosOrKw, False),
        (CallablePosOrKw, CallablePosOnly, True),
        (CallableKwOnlyOpt, CallableEmpty, True),
        (CallableEmpty, CallableKwOnlyOpt, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_callables_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected


class CallableToNone(Protocol):
    def __call__(self) -> None: ...


def to_none() -> None:
    return None


def none_to_int(x: None) -> int:
    return 1


# result: b = a
# `None` is `NoneType`, however the annotation gets to us
_none_1: Callable[[], None] = to_none
_none_2: CallableToNone = to_none
_none_3: Callable[[], int | None] = to_none
_none_4: Callable[[], int] = to_none  # type: ignore[assignment]
_none_5: Callable[[], type[None]] = to_none  # type: ignore[assignment]
_none_6: Callable[[None], int] = none_to_int
_none_7: Callable[[int], int] = none_to_int  # type: ignore[assignment]
_none_8: Callable[[], None] = cast(CallableToInt, None)  # type: ignore[assignment]
_none_9: CallableToNone = cast(Callable[[], None], None)
_none_10: tuple[None] = cast(tuple[None], None)
_none_11: tuple[int | None] = cast(tuple[None], None)
_none_12: tuple[int] = cast(tuple[None], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (to_none, Callable[[], None], True),
        (to_none, CallableToNone, True),
        (to_none, Callable[[], int | None], True),
        (to_none, Callable[[], int], False),
        (to_none, Callable[[], type[None]], False),
        (none_to_int, Callable[[None], int], True),
        (none_to_int, Callable[[int], int], False),
        (CallableToInt, Callable[[], None], False),
        (Callable[[], None], CallableToNone, True),
        (tuple[None], tuple[None], True),
        (tuple[None], tuple[int | None], True),
        (tuple[None], tuple[int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_callables_none_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.NoneType, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
