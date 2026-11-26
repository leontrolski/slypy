from __future__ import annotations
from typing import Callable, Protocol
from slypy import check, metatypes as m, runtime
from slypy.check import specialize

import pytest
from slypy.typeshed import builtins
from tests import helpers


def identity[T](x: T) -> T:
    return x


def pair[T, U](u: U, t: T) -> tuple[T, U]:
    return t, u


def first[T](xs: list[T]) -> T:
    return xs[0]


class ProtocolIdentity[T](Protocol):
    def __call__(self, x: T) -> T: ...


class CallableKwOnly(Protocol):
    def __call__(self, *, a: int) -> int: ...


class CallablePosOnly(Protocol):
    def __call__(self, x: int, /) -> int: ...


class CallablePosOrKw(Protocol):
    def __call__(self, x: int) -> int: ...


class Specialized:
    """Stands in for `fn[*args]`, which Python cannot spell."""

    def __init__(self, fn: Callable[..., object], *args: object) -> None:
        self.fn = fn
        self.args = args

    def __repr__(self) -> str:
        return f"{self.fn.__name__}[{', '.join(helpers.id_repr(arg) for arg in self.args)}]"


def convert_and_add_specialized(r: m.Registry, s: runtime.Scope, t: object) -> m.MetaType:
    if not isinstance(t, Specialized):
        return runtime.convert_and_add(r, s, t)
    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, t.fn))
    return m.FnSpecialized(name, tuple(runtime.convert_and_add(r, s, arg) for arg in t.args))


def test_fn_specialized() -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    specialized = convert_and_add_specialized(r, s, Specialized(pair, int, str))
    assert isinstance(specialized, m.FnSpecialized)

    # In declaration order, not the order they appear in the parameters
    assert repr(r.get(specialized.t).type_vars) == f"(T@{specialized.t!r}, U@{specialized.t!r})"
    assert specialize.specialize_fn(r, specialized) == m.Callable(
        name=m.FnName("tests.check.test_functions->pair"),
        type_vars=(),
        parameters=(
            m.Parameter(
                kind=m.ParameterKind.POSITIONAL_OR_KEYWORD,
                name="u",
                t=m.ClassName("builtins->str"),
            ),
            m.Parameter(
                kind=m.ParameterKind.POSITIONAL_OR_KEYWORD,
                name="t",
                t=m.ClassName("builtins->int"),
            ),
        ),
        returns=m.Tuple((m.ClassName("builtins->int"), m.ClassName("builtins->str"))),
    )


# result: b = a
# mypy cannot spell `identity[int]` either, it solves for `T` itself - so this only checks whether
# any specialization fits, the specialization it picks (or the closest miss) is in the test below
_fn_1: Callable[[int], int] = identity
_fn_2: Callable[[int], str] = identity  # type: ignore[assignment]
_fn_3: Callable[[int], int | str] = identity
_fn_4: Callable[[int, int], int] = identity  # type: ignore[assignment]
_fn_5: Callable[[int | str], int] = identity  # type: ignore[assignment]
_fn_6: Callable[[str, int], tuple[int, str]] = pair
_fn_7: Callable[[int, str], tuple[int, str]] = pair  # type: ignore[assignment]
_fn_8: Callable[[list[int]], int] = first
_fn_9: Callable[[list[int]], str] = first  # type: ignore[assignment]
_fn_10: CallablePosOrKw = identity
_fn_11: CallableKwOnly = identity  # type: ignore[assignment]
_fn_12: ProtocolIdentity[int] = identity
_fn_13: int = identity  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Specialized(identity, int), Callable[[int], int], True),
        (Specialized(identity, int), Callable[[int], str], False),
        (Specialized(identity, int), Callable[[int], int | str], True),
        (Specialized(identity, int), Callable[[int, int], int], False),
        (Specialized(identity, int | str), Callable[[int | str], int], False),
        (Specialized(pair, int, str), Callable[[str, int], tuple[int, str]], True),
        (Specialized(pair, str, int), Callable[[int, str], tuple[int, str]], False),
        (Specialized(first, int), Callable[[list[int]], int], True),
        (Specialized(first, int), Callable[[list[int]], str], False),
        (Specialized(identity, int), CallablePosOrKw, True),
        (Specialized(identity, int), CallableKwOnly, False),
        (Specialized(identity, int), ProtocolIdentity[int], True),
        (Specialized(identity, int), int, False),
        # No mypy equivalent, as it would solve for a different specialization
        (Specialized(identity, str), Callable[[int], int], False),
        (Specialized(identity, int | str), Callable[[int], int | str], True),
        (Specialized(pair, str, int), Callable[[str, int], tuple[int, str]], False),
        (Specialized(first, int | str), Callable[[list[int]], int | str], False),
        (Specialized(identity, str), CallablePosOrKw, False),
        (Specialized(identity, int), ProtocolIdentity[str], False),
        # No mypy equivalent, as a function cannot be used as an annotation
        (CallablePosOrKw, Specialized(identity, int), True),
        (CallablePosOnly, Specialized(identity, int), False),
        (ProtocolIdentity[int], Specialized(identity, int), True),
        (ProtocolIdentity[str], Specialized(identity, int), False),
        (Callable[[int], int], Specialized(identity, int), False),
        (Specialized(identity, int), Specialized(identity, int), True),
        (Specialized(identity, int), Specialized(identity, int | str), False),
        (Specialized(identity, int | str), Specialized(identity, int), False),
        (Specialized(identity, int), Specialized(first, int), False),
        (int, Specialized(identity, int), False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_fn_specialized_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.list)
    a_meta = convert_and_add_specialized(r, s, a)
    b_meta = convert_and_add_specialized(r, s, b)
    actual = check.issubtype(r, a_meta, b_meta)
    assert (actual is None) == expected, repr(actual)
