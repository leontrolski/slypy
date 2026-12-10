"""Whether the overloads of a function are valid in the first place, which `subtype` goes by them being.

Calling an overloaded function returns what the first overload that takes the arguments does, so:

- An overload that only takes what an earlier one does is never matched.
- An overload that takes all that an earlier one does has to return all that it does, as an argument that is seen
  as less than it is (an `int` as an `object`) only matches the later one.
- The implementation that is behind them has to take all that each overload does, and return what it does.

mypy checks each of these where it is defined, so the ones that it does not have as valid are ignored there.
"""

from __future__ import annotations
from dataclasses import replace
import typing
from typing import Any, Literal, Protocol, overload

import pytest
from slypy import constants, metatypes as m, runtime
from slypy.check import overloads
from slypy.typeshed import builtins
from tests import helpers


class A: ...


class B: ...


@overload
def valid(x: int) -> int: ...
@overload
def valid(x: str) -> str: ...
def valid(x: int | str) -> int | str:
    return x


@overload  # type: ignore[misc]
def single(x: int) -> int: ...
def single(x: int) -> int:
    return x


# The implementation takes all that each overload does
@overload
def implementation_not_annotated(x: int) -> int: ...
@overload
def implementation_not_annotated(x: str) -> str: ...
def implementation_not_annotated(x):  # type: ignore[no-untyped-def]
    return x


@overload
def implementation_any(x: int) -> int: ...
@overload
def implementation_any(x: str) -> str: ...
def implementation_any(*args: Any, **kwargs: Any) -> Any: ...


@overload
def implementation_default(x: int) -> int: ...
@overload
def implementation_default(x: int, y: int) -> str: ...
def implementation_default(x: int, y: int = 0) -> int | str:
    return x


@overload
def implementation_narrow(x: int) -> int: ...
@overload
def implementation_narrow(x: str) -> str: ...
def implementation_narrow(x: int) -> int | str:  # type: ignore[misc]
    return x


@overload
def implementation_short(x: int) -> int: ...
@overload
def implementation_short(x: str, y: str) -> str: ...
def implementation_short(x: int | str) -> int | str:  # type: ignore[misc]
    return x


@overload
def implementation_keyword(x: int) -> int: ...
@overload
def implementation_keyword(x: int, y: int, *args: int) -> str: ...
def implementation_keyword(x: int, *args: int) -> int | str:  # type: ignore[misc]
    return x


# And returns what each of them does: all of it, or else only some of it
@overload
def implementation_returns_some(x: int) -> object: ...
@overload
def implementation_returns_some(x: str) -> object: ...
def implementation_returns_some(x: int | str) -> int:
    return 1


@overload
def implementation_returns_other(x: int) -> int: ...
@overload
def implementation_returns_other(x: str) -> str: ...
def implementation_returns_other(x: int | str) -> bool:  # type: ignore[misc]
    return True


# Which it is specialized for when it is generic
@overload
def implementation_generic(x: int) -> list[int]: ...
@overload
def implementation_generic(x: str) -> list[str]: ...
def implementation_generic[T](x: T) -> list[T]:
    return [x]


@overload
def implementation_generic_other(x: int) -> list[str]: ...
@overload
def implementation_generic_other(x: str) -> list[int]: ...
def implementation_generic_other[T](x: T) -> list[T]:  # type: ignore[misc]
    return [x]


# An overload that only takes what an earlier one does is never matched
@overload
def never_wider(x: object) -> int: ...
@overload
def never_wider(x: int) -> int: ...  # type: ignore[overload-cannot-match]
def never_wider(x: object) -> int:
    return 1


@overload
def never_same(x: int) -> int: ...
@overload
def never_same(x: int) -> int: ...  # type: ignore[overload-cannot-match]
def never_same(x: int) -> int:
    return 1


@overload
def never_default(x: int, y: int = ...) -> int: ...
@overload
def never_default(x: int) -> str: ...  # type: ignore[overload-cannot-match]
def never_default(x: int, y: int = 0) -> int | str:
    return 1


@overload
def never_generic[T](x: T) -> T: ...
@overload
def never_generic(x: int) -> str: ...  # type: ignore[overload-cannot-match]
def never_generic(x: Any) -> Any: ...


@overload
def never_any(x: Any) -> int: ...
@overload
def never_any(x: int) -> str: ...  # type: ignore[overload-cannot-match]
def never_any(x: Any) -> int | str:
    return 1


@overload
def never_any_within(x: list[Any]) -> int: ...
@overload
def never_any_within(x: list[int]) -> str: ...
def never_any_within(x: Any) -> int | str:
    return 1


# Which it is not when there is something that only it takes
@overload
def matched_arity(x: int) -> int: ...
@overload
def matched_arity(x: int, y: int) -> str: ...
def matched_arity(x: int, y: int = 0) -> int | str:
    return 1


@overload
def matched_keyword(*, x: int) -> int: ...
@overload
def matched_keyword(*, y: int) -> str: ...
def matched_keyword(*, x: int = 0, y: int = 0) -> int | str:
    return 1


@overload
def matched_literal(x: Literal[True]) -> int: ...
@overload
def matched_literal(x: Literal[False]) -> str: ...
@overload
def matched_literal(x: bool) -> int | str: ...
def matched_literal(x: bool) -> int | str:
    return 1


@overload
def matched_generic(x: int) -> str: ...
@overload
def matched_generic[T](x: T) -> T: ...
def matched_generic(x: Any) -> Any: ...


@overload
def matched_other(x: A) -> int: ...
@overload
def matched_other(x: B) -> str: ...
def matched_other(x: A | B) -> int | str:
    return 1


# An overload that takes all that an earlier one does has to return all that it does
@overload
def overlap_returns(x: int) -> int: ...
@overload
def overlap_returns(x: object) -> object: ...
def overlap_returns(x: object) -> object:
    return 1


@overload
def overlap_wider(x: int) -> int: ...  # type: ignore[overload-overlap]
@overload
def overlap_wider(x: object) -> str: ...
def overlap_wider(x: object) -> int | str:
    return 1


@overload
def overlap_bool(x: bool) -> str: ...  # type: ignore[overload-overlap]
@overload
def overlap_bool(x: int) -> int: ...
def overlap_bool(x: int) -> int | str:
    return 1


@overload
def overlap_none(x: None) -> None: ...  # type: ignore[overload-overlap]
@overload
def overlap_none(x: int | None) -> int: ...
def overlap_none(x: int | None) -> int | None:
    return x


@overload
def overlap_args(x: int) -> int: ...  # type: ignore[overload-overlap]
@overload
def overlap_args(*args: object, **kwargs: object) -> str: ...
def overlap_args(*args: Any, **kwargs: Any) -> int | str:
    return 1


@overload
def overlap_generic[T](x: list[T]) -> T: ...  # type: ignore[overload-overlap]
@overload
def overlap_generic(x: object) -> str: ...
def overlap_generic(x: Any) -> Any: ...


@overload
def overlap_any_earlier(x: Any, y: int) -> int: ...  # type: ignore[overload-overlap]
@overload
def overlap_any_earlier(x: object, y: object) -> str: ...
def overlap_any_earlier(x: Any, y: Any) -> Any: ...


# Other than one that takes `Any`, which is how a fallback is spelt: it does not say what it takes
@overload
def fallback_any(x: int) -> int: ...
@overload
def fallback_any(x: Any) -> str: ...
def fallback_any(x: Any) -> int | str:
    return 1


@overload
def fallback_any_args(x: int) -> int: ...
@overload
def fallback_any_args(*args: Any, **kwargs: Any) -> str: ...
def fallback_any_args(*args: Any, **kwargs: Any) -> int | str:
    return 1


@overload
def fallback_any_some(x: bool, y: str) -> str: ...
@overload
def fallback_any_some(x: int, y: Any) -> int: ...
def fallback_any_some(x: Any, y: Any) -> Any: ...


@overload
def fallback_any_within(x: list[int]) -> int: ...
@overload
def fallback_any_within(x: list[Any]) -> str: ...
def fallback_any_within(x: Any) -> Any: ...


# See the FUTURE below
@overload
def fallback_not_annotated(x: int) -> int: ...
@overload
def fallback_not_annotated(x) -> str: ...  # type: ignore[no-untyped-def]
def fallback_not_annotated(x: Any) -> Any: ...


# Every pair of overloads is compared
@overload
def every(x: int) -> int: ...  # type: ignore[overload-overlap]
@overload
def every(x: object) -> str: ...
@overload
def every(x: int) -> int: ...  # type: ignore[overload-cannot-match]
def every(x: object) -> int | str:
    return 1


# See the FUTURE below
@overload
def partial_union(x: int | str) -> int: ...  # type: ignore[overload-overlap]
@overload
def partial_union(x: str | bytes) -> str: ...
def partial_union(x: int | str | bytes) -> int | str:
    return 1


class Methods[T]:
    @overload
    def method(self, default: None = None) -> T | None: ...
    @overload
    def method(self, default: T) -> T: ...
    def method(self, default: T | None = None) -> T | None:
        return default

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
    def explicit_self(self: Methods[int]) -> int: ...
    @overload
    def explicit_self(self: Methods[str]) -> str: ...
    def explicit_self(self) -> int | str:
        return 1

    @overload
    def never(self, x: object) -> int: ...
    @overload
    def never(self, x: int) -> int: ...  # type: ignore[overload-cannot-match]
    def never(self, x: object) -> int:
        return 1

    # See the FUTURE below
    @overload
    def partial_type_var(self, x: int) -> T: ...  # type: ignore[overload-overlap]
    @overload
    def partial_type_var(self, x: T) -> int: ...
    def partial_type_var(self, x: Any) -> Any: ...


class ProtocolMethods(Protocol):
    @overload
    def method(self, x: int) -> int: ...
    @overload
    def method(self, x: str) -> str: ...

    @overload
    def overlap(self, x: int) -> int: ...  # type: ignore[overload-overlap]
    @overload
    def overlap(self, x: object) -> str: ...


DISAGREE_ANY_WITHIN = pytest.mark.xfail(
    reason="DISAGREE: mypy only has an earlier overload take all that a later one does for an `Any` that is the whole "
    "of a parameter. A `list[int]` is always taken by a `list[Any]` that is before it, so this is never matched",
)
FUTURE_PARTIAL = pytest.mark.xfail(
    reason="FUTURE: overloads that only take some of the same things (a `str` here) without returning the same, "
    "which needs whether two types are disjoint: any two classes could have a subclass in common",
)
FUTURE_NOT_ANNOTATED = pytest.mark.xfail(
    reason="FUTURE: a parameter that is not annotated is `Any`, other than the `self` of a method (which is not a "
    "fallback). Which of the two it is is not known of a `m.Callable`, so this takes everything",
)

OverloadCheckExpected = (
    tuple[typing.Literal["take", "return"], int] | tuple[typing.Literal["never", "overlap"], int, int]
)


def _overloads_for_check_messages(fn: m.Callable) -> tuple[m.Callable, ...]:
    walked: m.Callable = m.walk_fn(
        fn,
        lambda inner: replace(
            inner,
            parameters=m.swap(inner.parameters, constants.UNKNOWN, constants.OBJECT),
            returns=m.swap(inner.returns, constants.UNKNOWN, constants.ANY),
        ),
    )
    return walked.overloads


def overload_check_messages(overloads_: tuple[m.Callable, ...], expected: list[OverloadCheckExpected]) -> list[str]:
    messages: list[str] = []
    for spec in expected:
        kind = spec[0]
        if kind == "take":
            i = spec[1]
            o = overloads_[i - 1]
            messages.append(f"the implementation does not take all that overload - {o!r} - does")
        elif kind == "return":
            i = spec[1]
            o = overloads_[i - 1]
            messages.append(f"the implementation does not return what overload - {o!r} - does")
        elif kind == "never":
            _, i, j = typing.cast(tuple[typing.Literal["never"], int, int], spec)
            x, y = overloads_[i - 1], overloads_[j - 1]
            messages.append(f"overload - {y!r} - is never matched, as overload - {x!r} - takes all that it does")
        elif kind == "overlap":
            _, i, j = typing.cast(tuple[typing.Literal["overlap"], int, int], spec)
            x, y = overloads_[i - 1], overloads_[j - 1]
            messages.append(
                f"overload - {y!r} - takes all that overload - {x!r} - does, without returning all that it does"
            )
        else:
            typing.assert_never(kind)
    return messages


@pytest.mark.parametrize(
    "fn, expected",
    [
        (valid, []),
        (implementation_not_annotated, []),
        (implementation_any, []),
        (implementation_default, []),
        (implementation_narrow, [("take", 2)]),
        (implementation_short, [("take", 2)]),
        (implementation_keyword, [("take", 2)]),
        (implementation_returns_some, []),
        (implementation_returns_other, [("return", 2)]),
        (implementation_generic, []),
        (implementation_generic_other, [("return", 1), ("return", 2)]),
        (never_wider, [("never", 1, 2)]),
        (never_same, [("never", 1, 2)]),
        (never_default, [("never", 1, 2)]),
        (never_generic, [("never", 1, 2)]),
        (never_any, [("never", 1, 2)]),
        pytest.param(never_any_within, [], marks=DISAGREE_ANY_WITHIN),
        (matched_arity, []),
        (matched_keyword, []),
        (matched_literal, []),
        (matched_generic, []),
        (matched_other, []),
        (overlap_returns, []),
        (overlap_wider, [("overlap", 1, 2)]),
        (overlap_bool, [("overlap", 1, 2)]),
        (overlap_none, [("overlap", 1, 2)]),
        (overlap_args, [("overlap", 1, 2)]),
        (overlap_generic, [("overlap", 1, 2)]),
        (overlap_any_earlier, [("overlap", 1, 2)]),
        (fallback_any, []),
        (fallback_any_args, []),
        (fallback_any_some, []),
        (fallback_any_within, []),
        pytest.param(fallback_not_annotated, [], marks=FUTURE_NOT_ANNOTATED),
        (every, [("overlap", 1, 2), ("never", 1, 3), ("never", 2, 3)]),
        pytest.param(partial_union, [("overlap", 1, 2)], marks=FUTURE_PARTIAL),
        ("Methods.method", []),
        ("Methods.class_method", []),
        ("Methods.static_method", []),
        ("Methods.explicit_self", []),
        ("Methods.never", [("never", 1, 2)]),
        pytest.param("Methods.partial_type_var", [("overlap", 1, 2)], marks=FUTURE_PARTIAL),
        ("ProtocolMethods.method", []),
        ("ProtocolMethods.overlap", [("overlap", 1, 2)]),
    ],
    ids=helpers.id_repr,
)
def test_check(fn: object, expected: list[OverloadCheckExpected]) -> None:
    r, s = helpers.registry(
        builtins.int, builtins.str, builtins.bool, builtins.list, builtins.object, builtins.NoneType
    )
    for cls in (Methods, ProtocolMethods):
        runtime.convert_and_add(r, s, cls)
    if isinstance(fn, str):  # a method
        name = m.FnName(f"{__name__}->{fn}")
    else:
        name = runtime.assert_name_fn(runtime.convert_and_add(r, s, fn))

    fn_callable = r.get(name)
    actual = overloads.check(r, fn_callable)
    expected_messages = overload_check_messages(_overloads_for_check_messages(fn_callable), expected)
    assert ([] if actual is None else [reason.message for reason in actual.because]) == expected_messages, repr(actual)


def test_check_because() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.bool, builtins.object)
    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, every))
    function = (
        "def every(x: builtins->int) -> builtins->int, "
        "def every(x: builtins->object) -> builtins->str, "
        "def every(x: builtins->int) -> builtins->int"
    )
    every_fn = r.get(name)
    overlap, never_1, never_2 = overload_check_messages(
        _overloads_for_check_messages(every_fn), [("overlap", 1, 2), ("never", 1, 3), ("never", 2, 3)]
    )
    assert repr(overloads.check(r, every_fn)) == (
        f"Overload[{function}] is not valid because:\n"
        f"  {overlap} because:\n"
        "    builtins->int is not a subtype of builtins->str because:\n"
        "      builtins->object is not a subtype of builtins->str\n"
        f"  {never_1}\n"
        f"  {never_2}"
    )

    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, implementation_returns_other))
    returns_other = r.get(name)
    function = (
        "def implementation_returns_other(x: builtins->int) -> builtins->int, "
        "def implementation_returns_other(x: builtins->str) -> builtins->str"
    )
    (return_msg,) = overload_check_messages(_overloads_for_check_messages(returns_other), [("return", 2)])
    assert repr(overloads.check(r, returns_other)) == (
        f"Overload[{function}] is not valid because:\n"
        f"  {return_msg} because:\n"
        "    builtins->str is not a subtype of builtins->bool because:\n"
        "      builtins->object is not a subtype of builtins->bool"
    )
