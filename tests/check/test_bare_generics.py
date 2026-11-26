"""A bare generic is one of two things, depending on whether it is an instance or the class object.

An instance of `X` is an `X[Any]` (see `specialize.with_defaults`). The class object `X` is generic: its type vars become those of
whatever is called on it, to be solved for (see `bare_as_generic`), so `X(1)` is an `X[int]`. That is what
`m.Type(X)` is, the annotation `type[X]` is `m.Type(X[Any])`.
"""

from __future__ import annotations
from typing import Callable, Protocol, Self, cast
from slypy import runtime

import pytest
from slypy.typeshed import builtins
from tests import helpers


class ProtocolCall[T](Protocol):
    def __call__(self, x: int) -> T: ...


class GenericParent[T]:
    def __init__(self, x: T) -> None: ...

    def get(self) -> T: ...  # type: ignore[empty-body]

    def set(self, x: T) -> None: ...

    def size(self) -> int: ...  # type: ignore[empty-body]

    def me(self) -> Self: ...  # type: ignore[empty-body]

    @classmethod
    def make(cls, x: T) -> Self: ...  # type: ignore[empty-body]

    @staticmethod
    def static(x: T) -> T: ...  # type: ignore[empty-body]


class GenericChild[T](GenericParent[T]): ...


class BareChild(GenericParent): ...  # type: ignore[type-arg]


# result: b = a
# An instance of a bare generic is `X[Any]`, which `strict` only allows with `type-arg` ignored
_bare_generic_1: GenericParent[int] = cast(GenericChild, None)  # type: ignore[type-arg]
_bare_generic_2: GenericParent[int] = cast(BareChild, None)
_bare_generic_3: GenericParent[str] = cast(BareChild, None)
_bare_generic_4: list[GenericParent[int]] = cast(list[GenericParent], None)  # type: ignore[type-arg]
_bare_generic_5: Callable[[GenericParent[int]], GenericParent[str]] = cast(
    Callable[[GenericParent], GenericParent],  # type: ignore[type-arg]
    None,
)
_bare_generic_6: GenericParent[str] = cast(GenericParent[int], None)  # type: ignore[assignment]
# The class object of a bare generic is called as `[T](x: T) -> GenericParent[T]`
_bare_generic_7: ProtocolCall[GenericParent[int]] = GenericParent
_bare_generic_8: ProtocolCall[GenericParent[str]] = GenericParent  # type: ignore[assignment]
_bare_generic_9: ProtocolCall[GenericParent[int]] = GenericChild
_bare_generic_10: ProtocolCall[GenericParent[str]] = GenericChild  # type: ignore[assignment]
_bare_generic_11: Callable[[int], GenericParent[int]] = GenericParent
# Unless it is not generic itself
_bare_generic_12: Callable[[str], BareChild] = BareChild


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (GenericChild, GenericParent[int], True),
        (BareChild, GenericParent[int], True),
        (BareChild, GenericParent[str], True),
        (list[GenericParent], list[GenericParent[int]], True),  # type: ignore[type-arg]
        (Callable[[GenericParent], GenericParent], Callable[[GenericParent[int]], GenericParent[str]], True),
        (GenericParent[int], GenericParent[str], False),
        (type[GenericParent], ProtocolCall[GenericParent[int]], True),
        (type[GenericParent], ProtocolCall[GenericParent[str]], False),
        (type[GenericChild], ProtocolCall[GenericParent[int]], True),
        (type[GenericChild], ProtocolCall[GenericParent[str]], False),
        (type[GenericParent], Callable[[int], GenericParent[int]], True),
        (type[BareChild], Callable[[str], BareChild], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_bare_generics_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType, builtins.list)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def _bare_generic_method_1(a: GenericParent) -> Callable[[], int]:  # type: ignore[type-arg]
    return a.get


def _bare_generic_method_2(a: BareChild) -> Callable[[], str]:
    return a.get


# result: b = a
# The methods of the class object are `[T](self: GenericParent[T]) -> T`
_bare_generic_method_3: Callable[[GenericParent[int]], int] = GenericParent.get
_bare_generic_method_4: Callable[[GenericParent[int]], str] = GenericParent.get  # type: ignore[assignment]
# `T` is only known from what `self` is
_bare_generic_method_5: Callable[[GenericParent[int]], int] = GenericParent.size
_bare_generic_method_6: Callable[[GenericChild[int]], GenericChild[int]] = GenericParent.me
_bare_generic_method_7: Callable[[GenericParent[int]], GenericParent[str]] = GenericParent.me  # type: ignore[assignment]
# Without a `self`
_bare_generic_method_8: Callable[[int], GenericParent[int]] = GenericParent.make
_bare_generic_method_9: Callable[[int], GenericParent[str]] = GenericParent.make  # type: ignore[assignment]
_bare_generic_method_10: Callable[[int], int] = GenericParent.static
_bare_generic_method_11: Callable[[int], str] = GenericParent.static  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (GenericParent, "get", Callable[[], int], True),
        (BareChild, "get", Callable[[], str], True),
        (type[GenericParent], "get", Callable[[GenericParent[int]], int], True),
        (type[GenericParent], "get", Callable[[GenericParent[int]], str], False),
        (type[GenericParent], "size", Callable[[GenericParent[int]], int], True),
        (type[GenericParent], "me", Callable[[GenericChild[int]], GenericChild[int]], True),
        (type[GenericParent], "me", Callable[[GenericParent[int]], GenericParent[str]], False),
        (type[GenericParent], "make", Callable[[int], GenericParent[int]], True),
        (type[GenericParent], "make", Callable[[int], GenericParent[str]], False),
        (type[GenericParent], "static", Callable[[int], int], True),
        (type[GenericParent], "static", Callable[[int], str], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_bare_generics_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object, builtins.NoneType)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


def test_convert_bare_base() -> None:
    # `BareChild.__orig_bases__` is that of `GenericParent`, which it inherits
    r, s = helpers.registry(builtins.object)
    parent = runtime.convert_and_add(r, s, GenericParent)
    cls = r.get(runtime.assert_name_class(runtime.convert_and_add(r, s, BareChild)))
    assert cls.bases == (parent,)
    assert cls.type_vars == ()
