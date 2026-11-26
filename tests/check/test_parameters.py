"""`align_parameters` pairs a positional-or-keyword parameter of `a` by position and by name, separately.

So it also has to check that a caller of `b` cannot fill it both ways at once, and that it accepts what `b` takes as
`**kwargs`. These were found by fuzzing against brute force (every call that binds to `b` has to bind to `a`).
"""

from __future__ import annotations
from typing import Callable, Protocol, cast

import pytest
from slypy.typeshed import builtins
from tests import helpers


class CallableKwargsStr(Protocol):
    def __call__(self, **kwargs: str) -> None: ...


class CallableYIntKwargsStr(Protocol):
    def __call__(self, *, y: int = 0, **kwargs: str) -> None: ...


class CallableYStrKwargsStr(Protocol):
    def __call__(self, *, y: str = "", **kwargs: str) -> None: ...


class CallablePosOnlyThenY(Protocol):
    def __call__(self, p: int, /, y: int) -> None: ...


class CallableYThenArgs(Protocol):
    def __call__(self, y: int, *args: int) -> None: ...


class CallablePosOnlyThenKwOnlyX(Protocol):
    def __call__(self, p: int, /, *, x: int = 0) -> None: ...


class CallableX(Protocol):
    def __call__(self, x: int) -> None: ...


class CallablePosOnlyThenKwargs(Protocol):
    def __call__(self, p: int, /, **kwargs: int) -> None: ...


class CallableYThenKwargs(Protocol):
    def __call__(self, y: int, **kwargs: int) -> None: ...


class CallableYDefaultThenKwargs(Protocol):
    def __call__(self, y: int = 0, **kwargs: int) -> None: ...


# result: b = cast(a, None)
# `b(y="")` puts a `str` in `y: int`
_parameters_1: CallableKwargsStr = cast(CallableYIntKwargsStr, None)  # type: ignore[assignment]
_parameters_2: CallableKwargsStr = cast(CallableYStrKwargsStr, None)
# `b(1, y=2)` fills `y` twice
_parameters_3: CallablePosOnlyThenY = cast(CallableYThenArgs, None)  # type: ignore[assignment]
_parameters_4: CallablePosOnlyThenKwargs = cast(CallableYThenKwargs, None)  # type: ignore[assignment]
# `b(1, x=2)` fills `x` twice
_parameters_5: CallablePosOnlyThenKwOnlyX = cast(CallableX, None)  # type: ignore[assignment]
# `y` cannot be a keyword of `b`, or is the same parameter of `b`, which cannot be filled twice
_parameters_6: Callable[[int, int], None] = cast(CallableYThenArgs, None)
_parameters_7: CallableYThenKwargs = cast(CallableYDefaultThenKwargs, None)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (CallableYIntKwargsStr, CallableKwargsStr, False),
        (CallableYStrKwargsStr, CallableKwargsStr, True),
        (CallableYThenArgs, CallablePosOnlyThenY, False),
        (CallableYThenKwargs, CallablePosOnlyThenKwargs, False),
        (CallableX, CallablePosOnlyThenKwOnlyX, False),
        (CallableYThenArgs, Callable[[int, int], None], True),
        (CallableYDefaultThenKwargs, CallableYThenKwargs, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_parameters_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
