"""Special forms that stand in for an ordinary type, as far as `issubtype` is concerned.

`TypeIs` and `TypeGuard` are `bool`: narrowing is not a question `issubtype` answers. `NoReturn` is `Never`.
`LiteralString` is `str`. `AnyStr` is a type var constrained to `bytes` and `str`.
"""

from __future__ import annotations

import builtins
from typing import AnyStr, Callable, Literal, LiteralString, Never, NoReturn, TypeGuard, TypeIs, cast

import pytest
from tests import helpers


def same(x: AnyStr) -> AnyStr:
    return x


# result: b = a
_guard_1: bool = cast(TypeGuard[int], None)
_guard_2: TypeGuard[str] = cast(bool, None)
_guard_3: TypeIs[int] = cast(TypeGuard[str], None)
_guard_4: int = cast(TypeIs[int], None)
_guard_5: str = cast(TypeGuard[str], None)  # type: ignore[assignment]

_return_1: Never = cast(NoReturn, None)
_return_2: NoReturn = cast(Never, None)
_return_3: int = cast(NoReturn, None)
_return_4: NoReturn = cast(int, None)  # type: ignore[assignment]

_literal_1: str = cast(LiteralString, None)
_literal_2: LiteralString = cast(Literal["a"], None)
_literal_3: LiteralString = cast(Literal["a", "b"], None)
_literal_4: object = cast(LiteralString, None)
_literal_5: LiteralString = cast(str, None)
_literal_6: LiteralString = cast(Literal[b"a"], None)  # type: ignore[assignment]
_literal_7: Literal["a"] = cast(LiteralString, None)  # type: ignore[assignment]

_any_str_1: Callable[[str], str] = same
_any_str_2: Callable[[bytes], bytes] = same
_any_str_3: Callable[[str], bytes] = same  # type: ignore[assignment]
_any_str_4: Callable[[int], int] = same  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (TypeGuard[int], bool, True),
        (bool, TypeGuard[str], True),
        (TypeIs[int], TypeGuard[str], True),
        (TypeIs[int], int, True),
        (TypeGuard[str], str, False),
        (NoReturn, Never, True),
        (Never, NoReturn, True),
        (NoReturn, int, True),
        (int, NoReturn, False),
        (LiteralString, str, True),
        (Literal["a"], LiteralString, True),
        (Literal["a", "b"], LiteralString, True),
        (LiteralString, object, True),
        (str, LiteralString, True),
        (Literal[b"a"], LiteralString, False),
        (LiteralString, Literal["a"], False),
        (same, Callable[[str], str], True),
        (same, Callable[[bytes], bytes], True),
        (same, Callable[[str], bytes], False),
        (same, Callable[[int], int], False),
        (AnyStr, str | bytes, True),
        (AnyStr, str, False),
        (str, AnyStr, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_special_forms(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.bool, builtins.int, builtins.str, builtins.bytes, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)
