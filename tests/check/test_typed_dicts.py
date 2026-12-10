"""A `m.TypedDict` is structural: neither its name nor its bases are of any importance, only what each of its keys is.

`a` is a subtype of `b` when whatever can be done to `b` is safe to do to `a`. So for each key of `b`:
- one that is read-only can only be read: that of `a` is a subtype of it, and is required if it is
- any other can be set too, so that of `a` is the same type and not read-only, and can be deleted if it is not required,
  so that of `a` is required only if it is

Every key that is not one of its fields is one of its extra items, which are never required. An open TypedDict (which
it is unless it says otherwise) could have any other key, so they are `ReadOnly[object]`. A closed one has no other
key, so they are `Never`. Or `extra_items` says what they are. That makes the rule above the only one: it holds for
each key of either TypedDict, and for the extra items themselves. `concrete.concrete_dict` is what a TypedDict is
along with its bases.

It is not the name of a class. Its methods are those of the typeshed's `_TypedDict`, which is a `Mapping` of `str` to
whatever its values could be. `concrete.concrete` says more of each one: what it is constructed from.
"""

from __future__ import annotations
from typing import (
    Annotated,
    Any,
    Callable,
    Generic,
    Literal,
    Mapping,
    Never,
    NotRequired,
    Protocol,
    ReadOnly,
    Required,
    TypedDict,
    TypeVar,
    cast,
)

import dataclasses

import pytest
import typing_extensions
from slypy import constants, metatypes as m, runtime
from slypy.check import concrete
from slypy.typeshed import builtins, typing as typeshed_typing
from slypy.typeshed.typing import Iterable
from tests import helpers

T = TypeVar("T")

# What each test needs, `_TypedDict` is only needed for the methods of a TypedDict
TYPESHED = (
    builtins.int,
    builtins.str,
    builtins.bool,
    builtins.list,
    builtins.object,
    builtins.NoneType,
    builtins.tuple,
    typeshed_typing._TypedDict,
)


class Movie(TypedDict):
    name: str
    year: int


class Film(TypedDict):
    name: str
    year: int


class Named(TypedDict):
    name: str


class BookBasedMovie(Movie):
    based_on: str


class BookBasedMovieFlat(TypedDict):
    name: str
    year: int
    based_on: str


class MovieOptionalYear(TypedDict):
    name: str
    year: int | None


class MovieBoolYear(TypedDict):
    name: str
    year: bool


class MovieAnyYear(TypedDict):
    name: str
    year: Any


Functional = TypedDict("Functional", {"name": str, "year": int})
FunctionalKeys = TypedDict("FunctionalKeys", {"not-an-identifier": int, "class": NotRequired[str]})
FunctionalKeysRequired = TypedDict("FunctionalKeysRequired", {"not-an-identifier": int, "class": str})


# result: b = cast(a, None)
# A TypedDict is structural
_typed_dict_1: Movie = cast(Movie, None)
_typed_dict_2: Movie = cast(Film, None)
_typed_dict_3: Film = cast(Movie, None)
_typed_dict_4: BookBasedMovieFlat = cast(BookBasedMovie, None)
_typed_dict_5: BookBasedMovie = cast(BookBasedMovieFlat, None)
_typed_dict_6: Movie = cast(Functional, None)
_typed_dict_7: Functional = cast(Movie, None)
# It can have more keys than its supertype, but not fewer
_typed_dict_8: Named = cast(Movie, None)
_typed_dict_9: Movie = cast(Named, None)  # type: ignore[assignment]
_typed_dict_10: Movie = cast(BookBasedMovie, None)
_typed_dict_11: BookBasedMovie = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_12: Named = cast(BookBasedMovie, None)
# A key can be set, so it is invariant
_typed_dict_13: MovieOptionalYear = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_14: Movie = cast(MovieOptionalYear, None)  # type: ignore[assignment]
_typed_dict_15: Movie = cast(MovieBoolYear, None)  # type: ignore[assignment]
_typed_dict_16: MovieBoolYear = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_17: Movie = cast(MovieAnyYear, None)
_typed_dict_18: MovieAnyYear = cast(Movie, None)
# The functional syntax allows keys that are not identifiers
_typed_dict_19: FunctionalKeys = cast(FunctionalKeys, None)
_typed_dict_20: FunctionalKeys = cast(FunctionalKeysRequired, None)  # type: ignore[assignment]
_typed_dict_21: FunctionalKeysRequired = cast(FunctionalKeys, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Movie, Movie, True),
        (Film, Movie, True),
        (Movie, Film, True),
        (BookBasedMovie, BookBasedMovieFlat, True),
        (BookBasedMovieFlat, BookBasedMovie, True),
        (Functional, Movie, True),
        (Movie, Functional, True),
        (Movie, Named, True),
        (Named, Movie, False),
        (BookBasedMovie, Movie, True),
        (Movie, BookBasedMovie, False),
        (BookBasedMovie, Named, True),
        (Movie, MovieOptionalYear, False),
        (MovieOptionalYear, Movie, False),
        (MovieBoolYear, Movie, False),
        (Movie, MovieBoolYear, False),
        (MovieAnyYear, Movie, True),
        (Movie, MovieAnyYear, True),
        (FunctionalKeys, FunctionalKeys, True),
        (FunctionalKeysRequired, FunctionalKeys, False),
        (FunctionalKeys, FunctionalKeysRequired, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dicts_e2e(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class MovieNotRequired(TypedDict):
    name: str
    year: NotRequired[int]


class MoviePartial(TypedDict, total=False):
    name: str
    year: int


class MoviePartialRequired(TypedDict, total=False):
    name: Required[str]
    year: int


class PartialChild(Movie, total=False):
    based_on: str


class PartialChildFlat(TypedDict):
    name: str
    year: int
    based_on: NotRequired[str]


class TotalChild(MoviePartial):
    based_on: str


class TotalChildFlat(TypedDict):
    name: NotRequired[str]
    year: NotRequired[int]
    based_on: str


# result: b = cast(a, None)
# A key that is not required can be deleted, which one that is required cannot be. Nor can it always be read
_typed_dict_required_1: MovieNotRequired = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_required_2: Movie = cast(MovieNotRequired, None)  # type: ignore[assignment]
# Leaving it out is not the same as it not being required: an open TypedDict could have that key as anything
_typed_dict_required_3: MovieNotRequired = cast(Named, None)  # type: ignore[assignment]
_typed_dict_required_4: Named = cast(MovieNotRequired, None)
# `total=False` is `NotRequired` for each key that does not say otherwise
_typed_dict_required_5: MovieNotRequired = cast(MoviePartialRequired, None)
_typed_dict_required_6: MoviePartialRequired = cast(MovieNotRequired, None)
_typed_dict_required_7: MovieNotRequired = cast(MoviePartial, None)  # type: ignore[assignment]
_typed_dict_required_8: MoviePartial = cast(MovieNotRequired, None)  # type: ignore[assignment]
_typed_dict_required_9: MoviePartial = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_required_10: Movie = cast(MoviePartial, None)  # type: ignore[assignment]
# Which is only so of the keys of the class itself, rather than those of its bases
_typed_dict_required_11: PartialChildFlat = cast(PartialChild, None)
_typed_dict_required_12: PartialChild = cast(PartialChildFlat, None)
_typed_dict_required_13: Movie = cast(PartialChild, None)
_typed_dict_required_14: BookBasedMovie = cast(PartialChild, None)  # type: ignore[assignment]
_typed_dict_required_15: PartialChild = cast(BookBasedMovie, None)  # type: ignore[assignment]
_typed_dict_required_16: TotalChildFlat = cast(TotalChild, None)
_typed_dict_required_17: TotalChild = cast(TotalChildFlat, None)
_typed_dict_required_18: MoviePartial = cast(TotalChild, None)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Movie, MovieNotRequired, False),
        (MovieNotRequired, Movie, False),
        (Named, MovieNotRequired, False),
        (MovieNotRequired, Named, True),
        (MoviePartialRequired, MovieNotRequired, True),
        (MovieNotRequired, MoviePartialRequired, True),
        (MoviePartial, MovieNotRequired, False),
        (MovieNotRequired, MoviePartial, False),
        (Movie, MoviePartial, False),
        (MoviePartial, Movie, False),
        (PartialChild, PartialChildFlat, True),
        (PartialChildFlat, PartialChild, True),
        (PartialChild, Movie, True),
        (PartialChild, BookBasedMovie, False),
        (BookBasedMovie, PartialChild, False),
        (TotalChild, TotalChildFlat, True),
        (TotalChildFlat, TotalChild, True),
        (TotalChild, MoviePartial, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_required(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class MovieReadOnly(TypedDict):
    name: str
    year: ReadOnly[int]


class MovieReadOnlyObject(TypedDict):
    name: str
    year: ReadOnly[object]


class MovieReadOnlyBool(TypedDict):
    name: str
    year: ReadOnly[bool]


class MovieReadOnlyNotRequired(TypedDict):
    name: str
    year: Annotated[NotRequired[ReadOnly[int]], "the order of these is of no importance"]


class NamedReadOnlyRating(TypedDict):
    name: str
    rating: ReadOnly[NotRequired[int]]


class NamedReadOnlyAnything(TypedDict):
    name: str
    rating: ReadOnly[NotRequired[object]]


# result: b = cast(a, None)
# A read-only key cannot be set, so it is covariant, and a key that can be set is a subtype of it
_typed_dict_read_only_1: MovieReadOnly = cast(Movie, None)
_typed_dict_read_only_2: Movie = cast(MovieReadOnly, None)  # type: ignore[assignment]
_typed_dict_read_only_3: MovieReadOnly = cast(MovieReadOnly, None)
_typed_dict_read_only_4: MovieReadOnly = cast(MovieBoolYear, None)
_typed_dict_read_only_5: MovieReadOnly = cast(MovieReadOnlyBool, None)
_typed_dict_read_only_6: MovieReadOnlyBool = cast(MovieReadOnly, None)  # type: ignore[assignment]
_typed_dict_read_only_7: MovieReadOnlyObject = cast(Movie, None)
_typed_dict_read_only_8: MovieReadOnlyObject = cast(MovieOptionalYear, None)
_typed_dict_read_only_9: MovieReadOnly = cast(MovieOptionalYear, None)  # type: ignore[assignment]
# Nor can it be deleted, so a required key is a subtype of one that is not
_typed_dict_read_only_10: MovieReadOnlyNotRequired = cast(MovieReadOnly, None)
_typed_dict_read_only_11: MovieReadOnlyNotRequired = cast(Movie, None)
_typed_dict_read_only_12: MovieReadOnlyNotRequired = cast(MovieNotRequired, None)
_typed_dict_read_only_13: MovieNotRequired = cast(MovieReadOnlyNotRequired, None)  # type: ignore[assignment]
# But not the other way around, see DISAGREE_READ_ONLY_REQUIRED below
_typed_dict_read_only_14: MovieReadOnly = cast(MovieReadOnlyNotRequired, None)
_typed_dict_read_only_15: MovieReadOnly = cast(MovieNotRequired, None)
# It can only be left out when it could be anything, as an open TypedDict could have that key as anything
_typed_dict_read_only_16: MovieReadOnlyNotRequired = cast(Named, None)  # type: ignore[assignment]
_typed_dict_read_only_17: NamedReadOnlyRating = cast(Named, None)  # type: ignore[assignment]
_typed_dict_read_only_18: NamedReadOnlyAnything = cast(NamedReadOnlyRating, None)
_typed_dict_read_only_19: NamedReadOnlyRating = cast(NamedReadOnlyAnything, None)  # type: ignore[assignment]
_typed_dict_read_only_20: Named = cast(NamedReadOnlyAnything, None)
# See DISAGREE_READ_ONLY_OBJECT below
_typed_dict_read_only_21: NamedReadOnlyAnything = cast(Named, None)  # type: ignore[assignment]
_typed_dict_read_only_22: NamedReadOnlyAnything = cast(Movie, None)  # type: ignore[assignment]

DISAGREE_READ_ONLY_REQUIRED = pytest.mark.xfail(
    reason="DISAGREE: mypy (like `pyright`) allows a key that is not required to be a subtype of a read-only one that "
    "is. The typing spec does not (nor does `ty`) as reading it could fail, so these are `False`"
)
DISAGREE_READ_ONLY_OBJECT = pytest.mark.xfail(
    reason="DISAGREE: mypy needs a TypedDict to have each key of its supertype. The typing spec allows it to leave out "
    "one that is `ReadOnly[NotRequired[object]]` (as do `ty` and `pyright`), so these are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Movie, MovieReadOnly, True),
        (MovieReadOnly, Movie, False),
        (MovieReadOnly, MovieReadOnly, True),
        (MovieBoolYear, MovieReadOnly, True),
        (MovieReadOnlyBool, MovieReadOnly, True),
        (MovieReadOnly, MovieReadOnlyBool, False),
        (Movie, MovieReadOnlyObject, True),
        (MovieOptionalYear, MovieReadOnlyObject, True),
        (MovieOptionalYear, MovieReadOnly, False),
        (MovieReadOnly, MovieReadOnlyNotRequired, True),
        (Movie, MovieReadOnlyNotRequired, True),
        (MovieNotRequired, MovieReadOnlyNotRequired, True),
        (MovieReadOnlyNotRequired, MovieNotRequired, False),
        pytest.param(MovieReadOnlyNotRequired, MovieReadOnly, True, marks=DISAGREE_READ_ONLY_REQUIRED),
        pytest.param(MovieNotRequired, MovieReadOnly, True, marks=DISAGREE_READ_ONLY_REQUIRED),
        (Named, MovieReadOnlyNotRequired, False),
        (Named, NamedReadOnlyRating, False),
        (NamedReadOnlyRating, NamedReadOnlyAnything, True),
        (NamedReadOnlyAnything, NamedReadOnlyRating, False),
        (NamedReadOnlyAnything, Named, True),
        pytest.param(Named, NamedReadOnlyAnything, False, marks=DISAGREE_READ_ONLY_OBJECT),
        pytest.param(Movie, NamedReadOnlyAnything, False, marks=DISAGREE_READ_ONLY_OBJECT),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_read_only(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class X(TypedDict):
    x: int


class Y(TypedDict):
    y: str


class XYZ(X, Y):
    z: bool


class XYZFlat(TypedDict):
    x: int
    y: str
    z: bool


class ReadOnlyBase(TypedDict):
    y: ReadOnly[NotRequired[int]]


class Override(ReadOnlyBase):
    y: bool  # type: ignore[misc]


class OverrideFlat(TypedDict):
    y: bool


# result: b = cast(a, None)
# A TypedDict has the keys of each of its bases
_typed_dict_bases_1: X = cast(XYZ, None)
_typed_dict_bases_2: Y = cast(XYZ, None)
_typed_dict_bases_3: XYZ = cast(X, None)  # type: ignore[assignment]
_typed_dict_bases_4: XYZFlat = cast(XYZ, None)
_typed_dict_bases_5: XYZ = cast(XYZFlat, None)
# It can override a read-only one with a subtype of it, see DISAGREE_OVERRIDE below
_typed_dict_bases_6: ReadOnlyBase = cast(Override, None)
_typed_dict_bases_7: Override = cast(ReadOnlyBase, None)  # type: ignore[assignment]
_typed_dict_bases_8: Override = cast(OverrideFlat, None)
_typed_dict_bases_9: OverrideFlat = cast(Override, None)  # type: ignore[assignment]

DISAGREE_OVERRIDE = pytest.mark.xfail(
    reason="DISAGREE: mypy does not allow a TypedDict to override a key of its bases, so `Override.y` is still that "
    "of `ReadOnlyBase`. The typing spec allows it of a read-only one (as do `ty` and `pyright`), so this is `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (XYZ, X, True),
        (XYZ, Y, True),
        (X, XYZ, False),
        (XYZ, XYZFlat, True),
        (XYZFlat, XYZ, True),
        (Override, ReadOnlyBase, True),
        (ReadOnlyBase, Override, False),
        (OverrideFlat, Override, True),
        pytest.param(Override, OverrideFlat, False, marks=DISAGREE_OVERRIDE),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_bases(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class Response[T](TypedDict):
    status: int
    payload: T


class ResponseOld(TypedDict, Generic[T]):
    status: int
    payload: T


class ResponseReadOnly[T](TypedDict):
    status: int
    payload: ReadOnly[T]


class ResponseInt(TypedDict):
    status: int
    payload: int


class IntResponse(Response[int]): ...


class ResponseMore[T](Response[list[T]]):
    more: T


class ResponseMoreInt(TypedDict):
    status: int
    payload: list[int]
    more: int


class ResponseDefault[T = int](TypedDict):
    status: int
    payload: T


class Shape[*Ts](TypedDict):
    dims: tuple[*Ts]


class Shape2D(TypedDict):
    dims: tuple[int, int]


# result: b = cast(a, None)
# A TypedDict can be generic. Its type var is invariant, as the key can be set
_typed_dict_generic_1: Response[int] = cast(Response[int], None)
_typed_dict_generic_2: Response[int | str] = cast(Response[int], None)  # type: ignore[assignment]
_typed_dict_generic_3: Response[int] = cast(Response[int | str], None)  # type: ignore[assignment]
_typed_dict_generic_4: Response[int] = cast(Response[bool], None)  # type: ignore[assignment]
_typed_dict_generic_5: Response[int] = cast(Response[Any], None)
_typed_dict_generic_6: Response[Any] = cast(Response[int], None)
# A bare one is of `Any`, which `strict` only allows with `type-arg` ignored
_typed_dict_generic_7: Response[int] = cast(Response, None)  # type: ignore[type-arg]
_typed_dict_generic_8: Response = cast(Response[int], None)  # type: ignore[type-arg]
# Being structural, it is whatever it is once it is specialized
_typed_dict_generic_9: Response[int] = cast(ResponseOld[int], None)
_typed_dict_generic_10: ResponseOld[int] = cast(Response[int], None)
_typed_dict_generic_11: Response[int] = cast(ResponseOld[str], None)  # type: ignore[assignment]
_typed_dict_generic_12: ResponseInt = cast(Response[int], None)
_typed_dict_generic_13: Response[int] = cast(ResponseInt, None)
_typed_dict_generic_14: Response[str] = cast(ResponseInt, None)  # type: ignore[assignment]
# The type var of a read-only key is covariant
_typed_dict_generic_15: ResponseReadOnly[int | str] = cast(ResponseReadOnly[int], None)
_typed_dict_generic_16: ResponseReadOnly[int] = cast(ResponseReadOnly[int | str], None)  # type: ignore[assignment]
_typed_dict_generic_17: ResponseReadOnly[int | str] = cast(Response[int], None)
_typed_dict_generic_18: Response[int] = cast(ResponseReadOnly[int], None)  # type: ignore[assignment]
# A base can be specialized, including with the type vars of the class
_typed_dict_generic_19: Response[int] = cast(IntResponse, None)
_typed_dict_generic_20: IntResponse = cast(Response[int], None)
_typed_dict_generic_21: Response[str] = cast(IntResponse, None)  # type: ignore[assignment]
_typed_dict_generic_22: ResponseInt = cast(IntResponse, None)
_typed_dict_generic_23: Response[list[int]] = cast(ResponseMore[int], None)
_typed_dict_generic_24: Response[int] = cast(ResponseMore[int], None)  # type: ignore[assignment]
_typed_dict_generic_25: ResponseMoreInt = cast(ResponseMore[int], None)
_typed_dict_generic_26: ResponseMore[int] = cast(ResponseMoreInt, None)
_typed_dict_generic_27: ResponseMore[str] = cast(ResponseMoreInt, None)  # type: ignore[assignment]
# A type var can have a default, and can be a `TypeVarTuple`
_typed_dict_generic_28: Response[int] = cast(ResponseDefault, None)
_typed_dict_generic_29: ResponseDefault = cast(Response[int], None)
_typed_dict_generic_30: Response[str] = cast(ResponseDefault, None)  # type: ignore[assignment]
_typed_dict_generic_31: Response[str] = cast(ResponseDefault[str], None)
_typed_dict_generic_32: Shape2D = cast(Shape[int, int], None)
_typed_dict_generic_33: Shape[int, int] = cast(Shape2D, None)
_typed_dict_generic_34: Shape2D = cast(Shape[int], None)  # type: ignore[assignment]
_typed_dict_generic_35: Shape[int, int] = cast(Shape[int, int], None)
_typed_dict_generic_36: Shape[int, int] = cast(Shape[int, str], None)  # type: ignore[assignment]
_typed_dict_generic_37: Shape[()] = cast(Shape[()], None)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Response[int], Response[int], True),
        (Response[int], Response[int | str], False),
        (Response[int | str], Response[int], False),
        (Response[bool], Response[int], False),
        (Response[Any], Response[int], True),
        (Response[int], Response[Any], True),
        (Response, Response[int], True),
        (Response[int], Response, True),
        (ResponseOld[int], Response[int], True),
        (Response[int], ResponseOld[int], True),
        (ResponseOld[str], Response[int], False),
        (Response[int], ResponseInt, True),
        (ResponseInt, Response[int], True),
        (ResponseInt, Response[str], False),
        (ResponseReadOnly[int], ResponseReadOnly[int | str], True),
        (ResponseReadOnly[int | str], ResponseReadOnly[int], False),
        (Response[int], ResponseReadOnly[int | str], True),
        (ResponseReadOnly[int], Response[int], False),
        (IntResponse, Response[int], True),
        (Response[int], IntResponse, True),
        (IntResponse, Response[str], False),
        (IntResponse, ResponseInt, True),
        (ResponseMore[int], Response[list[int]], True),
        (ResponseMore[int], Response[int], False),
        (ResponseMore[int], ResponseMoreInt, True),
        (ResponseMoreInt, ResponseMore[int], True),
        (ResponseMoreInt, ResponseMore[str], False),
        (ResponseDefault, Response[int], True),
        (Response[int], ResponseDefault, True),
        (ResponseDefault, Response[str], False),
        (ResponseDefault[str], Response[str], True),
        (Shape[int, int], Shape2D, True),
        (Shape2D, Shape[int, int], True),
        (Shape[int], Shape2D, False),
        (Shape[int, int], Shape[int, int], True),
        (Shape[int, str], Shape[int, int], False),
        (Shape[()], Shape[()], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_generic(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class Node(TypedDict):
    value: int
    next: Node | None


class Tree(TypedDict):
    value: int
    next: Tree | None


class Leaf(TypedDict):
    value: int
    next: None


class Holder[T]:
    def get(self) -> ResponseReadOnly[T]: ...  # type: ignore[empty-body]


class HolderMutable[T]:
    def get(self) -> Response[T]: ...  # type: ignore[empty-body]


# result: b = cast(a, None)
# A key can be a TypedDict, including the one that it is a key of
_typed_dict_within_1: Response[ResponseInt] = cast(Response[Response[int]], None)
_typed_dict_within_2: Response[Response[str]] = cast(Response[Response[int]], None)  # type: ignore[assignment]
_typed_dict_within_3: Tree = cast(Node, None)
_typed_dict_within_4: Node = cast(Tree, None)
_typed_dict_within_5: Node = cast(Leaf, None)  # type: ignore[assignment]
_typed_dict_within_6: Leaf = cast(Node, None)  # type: ignore[assignment]
# It is as structural within any other type
_typed_dict_within_7: list[Film] = cast(list[Movie], None)
_typed_dict_within_8: list[Movie] = cast(list[BookBasedMovie], None)  # type: ignore[assignment]
_typed_dict_within_9: tuple[Movie, ...] = cast(tuple[BookBasedMovie, ...], None)
_typed_dict_within_10: Film | None = cast(Movie | None, None)
_typed_dict_within_11: Named = cast(Movie | Named, None)
_typed_dict_within_12: Movie | Named = cast(Named, None)
_typed_dict_within_13: Movie | BookBasedMovie = cast(Named, None)  # type: ignore[assignment]
_typed_dict_within_14: Callable[[Movie], Named] = cast(Callable[[Named], Movie], None)
_typed_dict_within_15: Callable[[Named], Movie] = cast(Callable[[Movie], Named], None)  # type: ignore[assignment]
# The variance of a type var is inferred through one
_typed_dict_within_16: Holder[int | str] = cast(Holder[int], None)
_typed_dict_within_17: Holder[int] = cast(Holder[int | str], None)  # type: ignore[assignment]
_typed_dict_within_18: HolderMutable[int | str] = cast(HolderMutable[int], None)  # type: ignore[assignment]
_typed_dict_within_19: HolderMutable[int] = cast(HolderMutable[int | str], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Response[Response[int]], Response[ResponseInt], True),
        (Response[Response[int]], Response[Response[str]], False),
        (Node, Tree, True),
        (Tree, Node, True),
        (Leaf, Node, False),
        (Node, Leaf, False),
        (list[Movie], list[Film], True),
        (list[BookBasedMovie], list[Movie], False),
        (tuple[BookBasedMovie, ...], tuple[Movie, ...], True),
        (Movie | None, Film | None, True),
        (Movie | Named, Named, True),
        (Named, Movie | Named, True),
        (Named, Movie | BookBasedMovie, False),
        (Callable[[Named], Movie], Callable[[Movie], Named], True),
        (Callable[[Movie], Named], Callable[[Named], Movie], False),
        (Holder[int], Holder[int | str], True),
        (Holder[int | str], Holder[int], False),
        (HolderMutable[int], HolderMutable[int | str], False),
        (HolderMutable[int | str], HolderMutable[int], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_within(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class HasName:
    name: str


class ProtocolName(Protocol):
    name: str


# result: b = cast(a, None)
# Only a TypedDict is a subtype of a TypedDict
_typed_dict_other_1: object = cast(Movie, None)
_typed_dict_other_2: Movie = cast(object, None)  # type: ignore[assignment]
_typed_dict_other_3: Any = cast(Movie, None)
_typed_dict_other_4: Movie = cast(Any, None)
_typed_dict_other_5: Movie = cast(Never, None)
_typed_dict_other_6: Never = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_7: int = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_8: Movie = cast(int, None)  # type: ignore[assignment]
_typed_dict_other_9: Movie = cast(None, None)  # type: ignore[redundant-cast, assignment]
_typed_dict_other_10: None = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_11: Literal["name"] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_12: Movie = cast(Literal["name"], None)  # type: ignore[assignment]
_typed_dict_other_13: tuple[str, int] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_14: Movie = cast(tuple[str, int], None)  # type: ignore[assignment]
_typed_dict_other_15: type[Movie] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_16: Callable[..., Movie] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_17: Movie = cast(Callable[..., Movie], None)  # type: ignore[assignment]
# Its keys are not attributes
_typed_dict_other_18: HasName = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_19: Movie = cast(HasName, None)  # type: ignore[assignment]
_typed_dict_other_20: ProtocolName = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_other_21: Movie = cast(ProtocolName, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Movie, object, True),
        (object, Movie, False),
        (Movie, Any, True),
        (Any, Movie, True),
        (Never, Movie, True),
        (Movie, Never, False),
        (Movie, int, False),
        (int, Movie, False),
        (None, Movie, False),
        (Movie, None, False),
        (Movie, Literal["name"], False),
        (Literal["name"], Movie, False),
        (Movie, tuple[str, int], False),
        (tuple[str, int], Movie, False),
        (Movie, type[Movie], False),
        (Movie, Callable[..., Movie], False),
        (Callable[..., Movie], Movie, False),
        (Movie, HasName, False),
        (HasName, Movie, False),
        (Movie, ProtocolName, False),
        (ProtocolName, Movie, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_other(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ProtocolGetItem[T](Protocol):
    def __getitem__(self, key: str, /) -> T: ...


class ProtocolLen(Protocol):
    def __len__(self) -> int: ...


class ProtocolCopy[T](Protocol):
    def copy(self) -> T: ...


# result: b = cast(a, None)
# A TypedDict is a `Mapping` of `str` to whatever its values could be, which for an open one is anything
_typed_dict_mapping_1: Mapping[str, object] = cast(Movie, None)
_typed_dict_mapping_2: Mapping[str, object] = cast(Response[int], None)
_typed_dict_mapping_3: Mapping[str, Any] = cast(Movie, None)
_typed_dict_mapping_4: Mapping[str, int | str] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_5: Mapping[str, str] = cast(Named, None)  # type: ignore[assignment]
_typed_dict_mapping_6: Mapping[int, object] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_7: Mapping[Any, object] = cast(Movie, None)
_typed_dict_mapping_8: Movie = cast(Mapping[str, object], None)  # type: ignore[assignment]
_typed_dict_mapping_9: Movie = cast(Mapping[str, Any], None)  # type: ignore[assignment]
_typed_dict_mapping_10: Iterable[str] = cast(Movie, None)
_typed_dict_mapping_11: Iterable[object] = cast(Movie, None)
_typed_dict_mapping_12: Iterable[int] = cast(Movie, None)  # type: ignore[assignment]
# So it has the methods of one
_typed_dict_mapping_13: ProtocolGetItem[object] = cast(Movie, None)
_typed_dict_mapping_14: ProtocolGetItem[Any] = cast(Movie, None)
_typed_dict_mapping_15: ProtocolGetItem[int | str] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_16: ProtocolGetItem[str] = cast(Named, None)  # type: ignore[assignment]
_typed_dict_mapping_17: ProtocolLen = cast(Movie, None)
# It is not a `dict`, which can have any key set or deleted
_typed_dict_mapping_18: dict[str, object] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_19: dict[str, Any] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_20: Movie = cast(dict[str, object], None)  # type: ignore[assignment]
_typed_dict_mapping_21: Movie = cast(dict[str, Any], None)  # type: ignore[assignment]
# `copy` returns the TypedDict itself, see DISAGREE_COPY below
_typed_dict_mapping_22: ProtocolCopy[Mapping[str, object]] = cast(Movie, None)
_typed_dict_mapping_23: ProtocolCopy[Mapping[str, int]] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_24: ProtocolCopy[BookBasedMovie] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_25: ProtocolCopy[Response[str]] = cast(Response[int], None)  # type: ignore[assignment]
_typed_dict_mapping_26: ProtocolCopy[Movie] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_27: ProtocolCopy[Named] = cast(Movie, None)  # type: ignore[assignment]
_typed_dict_mapping_28: ProtocolCopy[BookBasedMovie] = cast(BookBasedMovie, None)  # type: ignore[assignment]
_typed_dict_mapping_29: ProtocolCopy[Response[int]] = cast(Response[int], None)  # type: ignore[assignment]

DISAGREE_COPY = pytest.mark.xfail(
    reason="DISAGREE: mypy only has `copy` return the TypedDict itself when it is called, as a member of a protocol "
    "it returns the typeshed's `_TypedDict`. We always return the TypedDict itself (like `ty` and `pyright`), so these "
    "are `True`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Movie, Mapping[str, object], True),
        (Response[int], Mapping[str, object], True),
        (Movie, Mapping[str, Any], True),
        (Movie, Mapping[str, int | str], False),
        (Named, Mapping[str, str], False),
        (Movie, Mapping[int, object], False),
        (Movie, Mapping[Any, object], True),
        (Mapping[str, object], Movie, False),
        (Mapping[str, Any], Movie, False),
        (Movie, Iterable[str], True),
        (Movie, Iterable[object], True),
        (Movie, Iterable[int], False),
        (Movie, ProtocolGetItem[object], True),
        (Movie, ProtocolGetItem[Any], True),
        (Movie, ProtocolGetItem[int | str], False),
        (Named, ProtocolGetItem[str], False),
        (Movie, ProtocolLen, True),
        (Movie, dict[str, object], False),
        (Movie, dict[str, Any], False),
        (dict[str, object], Movie, False),
        (dict[str, Any], Movie, False),
        (Movie, ProtocolCopy[Mapping[str, object]], True),
        (Movie, ProtocolCopy[Mapping[str, int]], False),
        (Movie, ProtocolCopy[BookBasedMovie], False),
        (Response[int], ProtocolCopy[Response[str]], False),
        pytest.param(Movie, ProtocolCopy[Movie], False, marks=DISAGREE_COPY),
        pytest.param(Movie, ProtocolCopy[Named], False, marks=DISAGREE_COPY),
        pytest.param(BookBasedMovie, ProtocolCopy[BookBasedMovie], False, marks=DISAGREE_COPY),
        pytest.param(Response[int], ProtocolCopy[Response[int]], False, marks=DISAGREE_COPY),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_mapping(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = cast(a, None)
# The class of a TypedDict is as structural as it is
_typed_dict_type_1: type[Movie] = cast(type[Movie], None)
_typed_dict_type_2: type[Movie] = cast(type[Film], None)
_typed_dict_type_3: type[Movie] = cast(type[BookBasedMovie], None)
_typed_dict_type_4: type[BookBasedMovie] = cast(type[Movie], None)  # type: ignore[assignment]
_typed_dict_type_5: type[Response[int]] = cast(type[Response[int]], None)
_typed_dict_type_6: type[Response[str]] = cast(type[Response[int]], None)  # type: ignore[assignment]
_typed_dict_type_7: type[Any] = cast(type[Movie], None)
_typed_dict_type_8: type[Movie] = cast(type[Any], None)
_typed_dict_type_9: type[object] = cast(type[Movie], None)
_typed_dict_type_10: object = cast(type[Movie], None)
_typed_dict_type_11: Movie = cast(type[Movie], None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[Movie], type[Movie], True),
        (type[Film], type[Movie], True),
        (type[BookBasedMovie], type[Movie], True),
        (type[Movie], type[BookBasedMovie], False),
        (type[Response[int]], type[Response[int]], True),
        (type[Response[int]], type[Response[str]], False),
        (type[Movie], type[Any], True),
        (type[Any], type[Movie], True),
        (type[Movie], type[object], True),
        (type[Movie], object, True),
        (type[Movie], Movie, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_type(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class CallMovie(Protocol):
    def __call__(self, *, name: str, year: int) -> Movie: ...


class CallMovieObject(Protocol):
    def __call__(self, *, name: str, year: int) -> object: ...


class CallMovieName(Protocol):
    def __call__(self, *, name: str) -> Movie: ...


class CallMovieStr(Protocol):
    def __call__(self, *, name: str, year: str) -> Movie: ...


class CallMovieMore(Protocol):
    def __call__(self, *, name: str, year: int, based_on: str) -> Movie: ...


class CallBookBasedMovie(Protocol):
    def __call__(self, *, name: str, year: int, based_on: str) -> BookBasedMovie: ...


class CallNotRequired(Protocol):
    def __call__(self, *, name: str) -> MovieNotRequired: ...


class CallNotRequiredYear(Protocol):
    def __call__(self, *, name: str, year: int) -> MovieNotRequired: ...


class CallResponse[T](Protocol):
    def __call__(self, *, status: int, payload: T) -> Response[T]: ...


class CallResponseList[T](Protocol):
    def __call__(self, *, status: int, payload: T) -> Response[list[T]]: ...


# result: b = a
# A TypedDict is constructed from its keys as keywords
_typed_dict_call_1: CallMovie = Movie
_typed_dict_call_2: CallMovieObject = Movie
_typed_dict_call_3: CallMovie = Film
_typed_dict_call_4: CallMovie = Functional
_typed_dict_call_5: CallMovieName = Movie  # type: ignore[assignment]
_typed_dict_call_6: CallMovieStr = Movie  # type: ignore[assignment]
_typed_dict_call_7: CallMovieMore = Movie  # type: ignore[assignment]
_typed_dict_call_8: Callable[..., Movie] = Movie
_typed_dict_call_9: Callable[[], Movie] = Movie  # type: ignore[assignment]
_typed_dict_call_10: Callable[[str, int], Movie] = Movie  # type: ignore[assignment]
_typed_dict_call_11: CallMovie = MovieReadOnly  # type: ignore[assignment]
# Along with those of its bases
_typed_dict_call_12: CallBookBasedMovie = BookBasedMovie
_typed_dict_call_13: CallMovieMore = BookBasedMovie
_typed_dict_call_14: CallMovie = BookBasedMovie  # type: ignore[assignment]
_typed_dict_call_15: CallBookBasedMovie = Movie  # type: ignore[assignment]
# A key that is not required has a default
_typed_dict_call_16: CallNotRequired = MovieNotRequired
_typed_dict_call_17: CallNotRequiredYear = MovieNotRequired
_typed_dict_call_18: CallNotRequired = Movie  # type: ignore[assignment]
_typed_dict_call_19: Callable[[], MoviePartial] = MoviePartial
_typed_dict_call_20: Callable[[], Movie] = MoviePartial  # type: ignore[assignment]
_typed_dict_call_21: Callable[[], Mapping[str, object]] = MoviePartial
# Which solves its type vars
_typed_dict_call_22: CallResponse[int] = Response
_typed_dict_call_23: CallResponse[str] = Response
_typed_dict_call_24: CallResponseList[int] = Response  # type: ignore[assignment]
_typed_dict_call_25: CallResponse[int] = Response[int]
_typed_dict_call_26: CallResponse[str] = Response[int]  # type: ignore[assignment]
_typed_dict_call_27: CallResponse[int] = ResponseOld
_typed_dict_call_28: CallResponse[int] = IntResponse
_typed_dict_call_29: CallResponse[str] = IntResponse  # type: ignore[assignment]
_typed_dict_call_30: CallResponse[str] = ResponseDefault
# The class of a TypedDict is a `type` of it
_typed_dict_call_31: type[Movie] = Movie
_typed_dict_call_32: type[Movie] = Film
_typed_dict_call_33: type[Movie] = BookBasedMovie
_typed_dict_call_34: type[BookBasedMovie] = Movie  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (type[Movie], CallMovie, True),
        (type[Movie], CallMovieObject, True),
        (type[Film], CallMovie, True),
        (type[Functional], CallMovie, True),
        (type[Movie], CallMovieName, False),
        (type[Movie], CallMovieStr, False),
        (type[Movie], CallMovieMore, False),
        (type[Movie], Callable[..., Movie], True),
        (type[Movie], Callable[[], Movie], False),
        (type[Movie], Callable[[str, int], Movie], False),
        (type[MovieReadOnly], CallMovie, False),
        (type[BookBasedMovie], CallBookBasedMovie, True),
        (type[BookBasedMovie], CallMovieMore, True),
        (type[BookBasedMovie], CallMovie, False),
        (type[Movie], CallBookBasedMovie, False),
        (type[MovieNotRequired], CallNotRequired, True),
        (type[MovieNotRequired], CallNotRequiredYear, True),
        (type[Movie], CallNotRequired, False),
        (type[MoviePartial], Callable[[], MoviePartial], True),
        (type[MoviePartial], Callable[[], Movie], False),
        (type[MoviePartial], Callable[[], Mapping[str, object]], True),
        (type[Response], CallResponse[int], True),
        (type[Response], CallResponse[str], True),
        (type[Response], CallResponseList[int], False),
        (type[Response[int]], CallResponse[int], True),
        (type[Response[int]], CallResponse[str], False),
        (type[ResponseOld], CallResponse[int], True),
        (type[IntResponse], CallResponse[int], True),
        (type[IntResponse], CallResponse[str], False),
        (type[ResponseDefault], CallResponse[str], True),
        (type[Movie], type[Movie], True),
        (type[Film], type[Movie], True),
        (type[BookBasedMovie], type[Movie], True),
        (type[Movie], type[BookBasedMovie], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_call(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


def payload[T](response: Response[T]) -> T:
    return response["payload"]


def same[T: Named](x: T) -> T:
    return x


# result: b = a
# The type vars of a function are solved through a TypedDict
_typed_dict_solve_1: Callable[[Response[int]], int] = payload
_typed_dict_solve_2: Callable[[Response[int]], str] = payload  # type: ignore[assignment]
_typed_dict_solve_3: Callable[[ResponseInt], int] = payload
_typed_dict_solve_4: Callable[[IntResponse], int] = payload
_typed_dict_solve_5: Callable[[IntResponse], str] = payload  # type: ignore[assignment]
_typed_dict_solve_6: Callable[[Movie], object] = payload  # type: ignore[assignment]
# And can be bound by one
_typed_dict_solve_7: Callable[[Movie], Movie] = same
_typed_dict_solve_8: Callable[[Movie], BookBasedMovie] = same  # type: ignore[assignment]
_typed_dict_solve_9: Callable[[Named], Named] = same
_typed_dict_solve_10: Callable[[X], X] = same  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (payload, Callable[[Response[int]], int], True),
        (payload, Callable[[Response[int]], str], False),
        (payload, Callable[[ResponseInt], int], True),
        (payload, Callable[[IntResponse], int], True),
        (payload, Callable[[IntResponse], str], False),
        (payload, Callable[[Movie], object], False),
        (same, Callable[[Movie], Movie], True),
        (same, Callable[[Movie], BookBasedMovie], False),
        (same, Callable[[Named], Named], True),
        (same, Callable[[X], X], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_solve(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


MOVIE = Movie(name="Alien", year=1979)
RESPONSE = Response[int](status=200, payload=1)

# result: b = a
# The methods are those of the `Mapping`, along with `copy`
_typed_dict_method_1: Callable[[], Movie] = MOVIE.copy
_typed_dict_method_2: Callable[[], Named] = MOVIE.copy
_typed_dict_method_3: Callable[[], BookBasedMovie] = MOVIE.copy  # type: ignore[assignment]
_typed_dict_method_4: Callable[[], Response[int]] = RESPONSE.copy
_typed_dict_method_5: Callable[[], Response[str]] = RESPONSE.copy  # type: ignore[assignment]
_typed_dict_method_6: Callable[[], int] = MOVIE.__len__
_typed_dict_method_7: Callable[[Movie], int] = MOVIE.__len__  # type: ignore[assignment]
# As a method `__getitem__` takes any `str`, so it returns whatever any of the values could be
_typed_dict_method_8: Callable[[str], object] = MOVIE.__getitem__
_typed_dict_method_9: Callable[[str], int] = MOVIE.__getitem__  # type: ignore[assignment]
# The class object has them unbound, like any other class
_typed_dict_method_10: Callable[[Movie], Movie] = Movie.copy
_typed_dict_method_11: Callable[[Movie], int] = Movie.__len__
_typed_dict_method_12: Callable[[Movie, str], object] = Movie.__getitem__


# A key is not an attribute
def _typed_dict_method_13(movie: Movie) -> object:
    return movie.name  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (Movie, "copy", Callable[[], Movie], True),
        (Movie, "copy", Callable[[], Named], True),
        (Movie, "copy", Callable[[], BookBasedMovie], False),
        (Response[int], "copy", Callable[[], Response[int]], True),
        (Response[int], "copy", Callable[[], Response[str]], False),
        (Movie, "__len__", Callable[[], int], True),
        (Movie, "__len__", Callable[[Movie], int], False),
        (Movie, "__getitem__", Callable[[str], object], True),
        (Movie, "__getitem__", Callable[[str], int], False),
        (type[Movie], "copy", Callable[[Movie], Movie], True),
        (type[Movie], "__len__", Callable[[Movie], int], True),
        (type[Movie], "__getitem__", Callable[[Movie, str], object], True),
        (Movie, "name", object, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_methods(a: object, method_name: str, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


# mypy does not know of `closed` or `extra_items` yet, which until 3.15 are only those of `typing_extensions`. So the
# classes are `call-arg` ignored, and without mypy to say what the result is, it is that of the typing spec (and `ty`)
class MovieClosed(typing_extensions.TypedDict, closed=True):  # type: ignore[call-arg]
    name: str
    year: int


class NamedClosed(typing_extensions.TypedDict, closed=True):  # type: ignore[call-arg]
    name: str


class NamedClosedChild(NamedClosed): ...


class MovieNotRequiredClosed(typing_extensions.TypedDict, closed=True):  # type: ignore[call-arg]
    name: str
    year: NotRequired[int]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        # A closed TypedDict has no other keys, so only an open one can be its supertype with fewer keys than it
        (MovieClosed, MovieClosed, True),
        (MovieClosed, Movie, True),
        (Movie, MovieClosed, False),
        (MovieClosed, Named, True),
        (MovieClosed, NamedClosed, False),
        (NamedClosed, MovieClosed, False),
        # It can leave out a key that is not required, but only a read-only one: it cannot have that key set
        (NamedClosed, MovieReadOnlyNotRequired, True),
        (Named, MovieReadOnlyNotRequired, False),
        (NamedClosed, MovieNotRequired, False),
        (NamedClosed, MovieNotRequiredClosed, False),
        (MovieNotRequiredClosed, NamedClosed, False),
        (MovieClosed, MovieNotRequiredClosed, False),
        # A TypedDict is as closed as its bases
        (NamedClosedChild, NamedClosed, True),
        (NamedClosed, NamedClosedChild, True),
        (NamedClosedChild, Named, True),
        (Named, NamedClosedChild, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_closed(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class NamedExtraInt(typing_extensions.TypedDict, extra_items=int):  # type: ignore[call-arg]
    name: str


class NamedExtraStr(typing_extensions.TypedDict, extra_items=str):  # type: ignore[call-arg]
    name: str


class NamedExtraReadOnly(typing_extensions.TypedDict, extra_items=ReadOnly[int | str]):  # type: ignore[call-arg]
    name: str


class NamedExtraNever(typing_extensions.TypedDict, extra_items=Never):  # type: ignore[call-arg]
    name: str


class NamedExtraObject(typing_extensions.TypedDict, extra_items=ReadOnly[object]):  # type: ignore[call-arg]
    name: str


class NamedExtra[T](typing_extensions.TypedDict, extra_items=T):  # type: ignore[call-arg, misc]
    name: str


class MovieExtraInt(typing_extensions.TypedDict, extra_items=int):  # type: ignore[call-arg]
    name: str
    year: int


class NamedExtraIntYear(NamedExtraInt):
    year: NotRequired[int]


class NamedExtraIntYearFlat(typing_extensions.TypedDict, extra_items=int):  # type: ignore[call-arg]
    name: str
    year: NotRequired[int]


class ClosedChild(NamedExtraReadOnly, closed=True):  # type: ignore[call-arg]
    pass


class NarrowerChild(NamedExtraReadOnly, extra_items=str):  # type: ignore[call-arg]
    pass


class IntDict(typing_extensions.TypedDict, extra_items=int):  # type: ignore[call-arg]
    pass


class IntDictWithNum(IntDict):
    num: NotRequired[int]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        # `extra_items` is what every other key is. Like any key it is invariant, unless it is read-only
        (NamedExtraInt, NamedExtraInt, True),
        (NamedExtraInt, Named, True),
        (Named, NamedExtraInt, False),
        (NamedExtraInt, NamedExtraStr, False),
        (NamedExtraInt, NamedExtraReadOnly, True),
        (NamedExtraStr, NamedExtraReadOnly, True),
        (NamedExtraReadOnly, NamedExtraInt, False),
        (NamedExtra[int], NamedExtraInt, True),
        (NamedExtraInt, NamedExtra[int], True),
        (NamedExtra[int], NamedExtra[int | str], False),
        (NamedExtra[str], NamedExtraInt, False),
        # Closed is `extra_items=Never`, and open is `extra_items=ReadOnly[object]`
        (NamedExtraNever, NamedClosed, True),
        (NamedClosed, NamedExtraNever, True),
        (NamedExtraObject, Named, True),
        (Named, NamedExtraObject, True),
        (NamedClosed, NamedExtraInt, False),
        (NamedExtraInt, NamedClosed, False),
        (NamedClosed, NamedExtraReadOnly, True),
        (NamedExtraReadOnly, NamedClosed, False),
        # A key of one that the other does not have is one of its extra items, which are not required
        (NamedExtraInt, Movie, False),
        (NamedExtraInt, MovieNotRequired, True),
        (NamedExtraStr, MovieNotRequired, False),
        (NamedExtraReadOnly, MovieNotRequired, False),
        (NamedExtraInt, MovieReadOnlyNotRequired, True),
        (NamedExtraStr, MovieReadOnlyNotRequired, False),
        (NamedExtraReadOnly, MovieReadOnlyNotRequired, False),
        (MovieExtraInt, NamedExtraInt, False),
        (MovieExtraInt, NamedExtraReadOnly, True),
        (MovieClosed, NamedExtraInt, False),
        (MovieClosed, NamedExtraReadOnly, True),
        (Movie, NamedExtraReadOnly, False),
        (IntDictWithNum, IntDict, True),
        (IntDict, IntDictWithNum, True),
        # A TypedDict has the extra items of its bases
        (NamedExtraIntYear, NamedExtraInt, True),
        (NamedExtraInt, NamedExtraIntYear, True),
        (NamedExtraIntYear, NamedExtraIntYearFlat, True),
        (NamedExtraIntYearFlat, NamedExtraIntYear, True),
        (NamedExtraIntYear, MovieExtraInt, False),
        # Read-only ones can be overridden with a subtype of them, or with it being closed
        (NarrowerChild, NamedExtraStr, True),
        (NamedExtraStr, NarrowerChild, True),
        (NarrowerChild, NamedExtraReadOnly, True),
        (NamedExtraReadOnly, NarrowerChild, False),
        (ClosedChild, NamedClosed, True),
        (NamedClosed, ClosedChild, True),
        (ClosedChild, NamedExtraReadOnly, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_extra_items(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class CallName(Protocol):
    def __call__(self, *, name: str) -> Mapping[str, object]: ...


class CallNameInts(Protocol):
    def __call__(self, *, name: str, **kwargs: int) -> Mapping[str, object]: ...


class CallNameStrs(Protocol):
    def __call__(self, *, name: str, **kwargs: str) -> Mapping[str, object]: ...


FUTURE_DICT = pytest.mark.xfail(
    reason="FUTURE: a TypedDict is a `dict[str, T]` when its extra items are `T` and can be set, and each of its keys "
    "is `NotRequired[T]`"
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        # Without any other keys, a closed TypedDict is a `Mapping` of the values of its keys alone
        (NamedClosed, Mapping[str, str], True),
        (NamedClosed, Mapping[str, int], False),
        (MovieClosed, Mapping[str, int | str], True),
        (MovieClosed, Mapping[str, str], False),
        (Named, Mapping[str, str], False),
        # One with `extra_items` is a `Mapping` of those too
        (NamedExtraStr, Mapping[str, str], True),
        (NamedExtraInt, Mapping[str, int], False),
        (NamedExtraInt, Mapping[str, int | str], True),
        (NamedExtraReadOnly, Mapping[str, int | str], True),
        (NamedExtraInt, Mapping[str, object], True),
        (NamedExtraInt, ProtocolGetItem[int | str], True),
        (NamedExtraInt, ProtocolGetItem[str], False),
        # `ty` has this as `False`: its `__getitem__` only takes the keys of a closed TypedDict, ours is that of the
        # `Mapping`
        (NamedClosed, ProtocolGetItem[str], True),
        # It is still not a `dict`
        (IntDict, dict[str, str], False),
        (NamedExtraInt, dict[str, int], False),
        (NamedClosed, dict[str, str], False),
        (dict[str, int], IntDict, False),
        pytest.param(IntDict, dict[str, int], True, marks=FUTURE_DICT),
        pytest.param(IntDictWithNum, dict[str, int], True, marks=FUTURE_DICT),
        # Only one with `extra_items` is constructed from any other keyword
        (type[Named], CallName, True),
        (type[Named], CallNameInts, False),
        (type[NamedClosed], CallName, True),
        (type[NamedClosed], CallNameInts, False),
        (type[NamedExtraInt], CallName, True),
        (type[NamedExtraInt], CallNameInts, True),
        (type[NamedExtraInt], CallNameStrs, False),
        (type[NamedExtraReadOnly], CallNameInts, True),
        (type[NamedExtraReadOnly], CallNameStrs, True),
        (type[NamedExtraIntYear], CallNameInts, True),
        (type[NamedExtra], CallNameInts, True),
        (type[NamedExtra[str]], CallNameInts, False),
        (type[NamedExtra[str]], CallNameStrs, True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_typed_dict_extra_items_mapping(a: object, b: object, expected: bool) -> None:
    r, s = helpers.registry(*TYPESHED)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


class ExtraString(typing_extensions.TypedDict, extra_items="int | None"):  # type: ignore[call-arg]
    pass


class ExtraNone(typing_extensions.TypedDict, extra_items=None):  # type: ignore[call-arg]
    pass


Int = m.ClassName("builtins->int")
Str = m.ClassName("builtins->str")
Bool = m.ClassName("builtins->bool")


def _name(t: type[object]) -> m.TypedDictName:
    return m.TypedDictName(f"tests.check.test_typed_dicts->{t.__name__}")


def _extra_items(t: m.MetaType, readonly: bool = False) -> m.DictField:
    return m.DictField("__extra_items__", t, required=False, readonly=readonly)


@pytest.mark.parametrize(
    "t, expected",
    [
        (Movie, m.TypedDict(_name(Movie), (), (), (m.DictField("name", Str), m.DictField("year", Int)))),
        (Functional, m.TypedDict(_name(Functional), (), (), (m.DictField("name", Str), m.DictField("year", Int)))),
        # Only the fields of the class itself, each as required as the `total` of the class unless it says otherwise
        (BookBasedMovie, m.TypedDict(_name(BookBasedMovie), (), (_name(Movie),), (m.DictField("based_on", Str),))),
        (
            PartialChild,
            m.TypedDict(_name(PartialChild), (), (_name(Movie),), (m.DictField("based_on", Str, required=False),)),
        ),
        (
            MoviePartialRequired,
            m.TypedDict(
                _name(MoviePartialRequired),
                (),
                (),
                (m.DictField("name", Str), m.DictField("year", Int, required=False)),
            ),
        ),
        (
            MovieReadOnlyNotRequired,
            m.TypedDict(
                _name(MovieReadOnlyNotRequired),
                (),
                (),
                (m.DictField("name", Str), m.DictField("year", Int, required=False, readonly=True)),
            ),
        ),
        # Which includes one that overrides that of a base
        (Override, m.TypedDict(_name(Override), (), (_name(ReadOnlyBase),), (m.DictField("y", Bool),))),
        (
            IntResponse,
            m.TypedDict(
                _name(IntResponse),
                (),
                (m.Specialized(_name(Response), m.Tuple.make((Int,))),),
                (),
            ),
        ),
        # Neither `closed` nor `extra_items` is that of its bases, `concrete.concrete_dict` has those
        (
            MovieClosed,
            m.TypedDict(
                _name(MovieClosed),
                (),
                (),
                (m.DictField("name", Str), m.DictField("year", Int)),
                kind="closed",
            ),
        ),
        (NamedClosedChild, m.TypedDict(_name(NamedClosedChild), (), (_name(NamedClosed),), ())),
        (
            NamedExtraReadOnly,
            m.TypedDict(
                _name(NamedExtraReadOnly),
                (),
                (),
                (m.DictField("name", Str),),
                extra_items=_extra_items(m.Union.make(Int, Str), readonly=True),
            ),
        ),
        (
            NarrowerChild,
            m.TypedDict(_name(NarrowerChild), (), (_name(NamedExtraReadOnly),), (), extra_items=_extra_items(Str)),
        ),
        (
            ExtraString,
            m.TypedDict(
                _name(ExtraString),
                (),
                (),
                (),
                extra_items=_extra_items(m.Union.make(Int, m.ClassName("builtins->NoneType"))),
            ),
        ),
        # Rather than there not being any
        (
            ExtraNone,
            m.TypedDict(_name(ExtraNone), (), (), (), extra_items=_extra_items(m.ClassName("builtins->NoneType"))),
        ),
    ],
    ids=helpers.id_repr,
)
def test_convert_typed_dict(t: type[object], expected: m.TypedDict) -> None:
    r, s = helpers.registry(*TYPESHED)
    assert r.get(runtime.assert_name_typed_dict(runtime.convert_and_add(r, s, t))) == expected


def test_convert_typed_dict_generic() -> None:
    r, s = helpers.registry(*TYPESHED)
    name = runtime.assert_name_typed_dict(runtime.convert_and_add(r, s, ResponseMore))
    type_var = m.TypeVar(
        name="T",
        index=0,
        at=name,
        bound=m.Intersection.make(),
        variance=m.Variance.INFER_VARIANCE,
    )
    list_ = m.Specialized(m.ClassName("builtins->list"), m.Tuple.make((type_var,)))
    assert r.get(name) == m.TypedDict(
        name,
        (type_var,),
        (m.Specialized(_name(Response), m.Tuple.make((list_,))),),
        (m.DictField("more", type_var),),
    )
    assert runtime.convert_and_add(r, s, ResponseMore[int]) == m.Specialized(name, m.Tuple.make((Int,)))
    assert r.get(_name(Response)).type_vars == (dataclasses.replace(type_var, at=_name(Response)),)
    assert r.get(runtime.assert_name_typed_dict(runtime.convert_and_add(r, s, ResponseOld))).type_vars == (
        dataclasses.replace(type_var, at=_name(ResponseOld), variance=m.Variance.INVARIANT),
    )


@pytest.mark.parametrize(
    "t, fields, extra, kind",
    [
        # The fields of its bases come first, each of which it can override
        (
            BookBasedMovie,
            (m.DictField("name", Str), m.DictField("year", Int), m.DictField("based_on", Str)),
            constants.TYPED_DICT_OPEN,
            "open",
        ),
        (
            XYZ,
            (m.DictField("x", Int), m.DictField("y", Str), m.DictField("z", Bool)),
            constants.TYPED_DICT_OPEN,
            "open",
        ),
        (Override, (m.DictField("y", Bool),), constants.TYPED_DICT_OPEN, "open"),
        # Each of which is specialized
        (
            ResponseMore[int],
            (
                m.DictField("status", Int),
                m.DictField("payload", m.Specialized(m.ClassName("builtins->list"), m.Tuple.make((Int,)))),
                m.DictField("more", Int),
            ),
            constants.TYPED_DICT_OPEN,
            "open",
        ),
        (IntResponse, (m.DictField("status", Int), m.DictField("payload", Int)), constants.TYPED_DICT_OPEN, "open"),
        (Response, (m.DictField("status", Int), m.DictField("payload", m.Any())), constants.TYPED_DICT_OPEN, "open"),
        (
            ResponseDefault,
            (m.DictField("status", Int), m.DictField("payload", Int)),
            constants.TYPED_DICT_OPEN,
            "open",
        ),
        # It is as open as its bases, unless it says otherwise
        (NamedClosed, (m.DictField("name", Str),), constants.TYPED_DICT_CLOSED, "closed"),
        (NamedClosedChild, (m.DictField("name", Str),), constants.TYPED_DICT_CLOSED, "closed"),
        (
            NamedExtraIntYear,
            (m.DictField("name", Str), m.DictField("year", Int, required=False)),
            _extra_items(Int),
            "extra_items",
        ),
        (NarrowerChild, (m.DictField("name", Str),), _extra_items(Str), "extra_items"),
        (ClosedChild, (m.DictField("name", Str),), constants.TYPED_DICT_CLOSED, "closed"),
        (NamedExtra[int], (m.DictField("name", Str),), _extra_items(Int), "extra_items"),
    ],
    ids=helpers.id_repr,
)
def test_concrete_dict(t: object, fields: tuple[m.DictField, ...], extra: m.DictField, kind: str) -> None:
    r, s = helpers.registry(*TYPESHED)
    u = runtime.convert_and_add(r, s, t)
    assert m.is_either(u, m.TypedDictName)
    actual = concrete.concrete_dict(r, u)
    assert (tuple(actual.fields.values()), actual.extra, actual.kind) == (fields, extra, kind)
    assert tuple(actual.fields) == tuple(field.name for field in fields)


@pytest.mark.parametrize(
    "t, expected",
    [
        (Movie, m.Union.make(Str, Int, constants.OBJECT)),
        (MovieClosed, m.Union.make(Str, Int)),
        (NamedClosed, Str),
        (NamedExtraInt, m.Union.make(Str, Int)),
        (Response[int], m.Union.make(Int, constants.OBJECT)),
    ],
    ids=helpers.id_repr,
)
def test_as_mapping(t: object, expected: m.MetaType) -> None:
    r, s = helpers.registry(*TYPESHED)
    u = runtime.convert_and_add(r, s, t)
    assert m.is_either(u, m.TypedDictName)
    assert concrete.as_class(r, u) == m.Specialized(constants.TYPED_DICT, m.Tuple.make((expected,)))


def test_issubtype_typed_dict_because() -> None:
    r, s = helpers.registry(*TYPESHED)
    prefix = "tests.check.test_typed_dicts->"
    assert repr(helpers.issubtype(r, s, Named, Movie)) == (
        f"{prefix}Named is not a subtype of {prefix}Movie because:\n"
        f"  key year is required in {prefix}Movie, but not in {prefix}Named"
    )
    assert repr(helpers.issubtype(r, s, MovieReadOnly, Movie)) == (
        f"{prefix}MovieReadOnly is not a subtype of {prefix}Movie because:\n"
        f"  key year is read-only in {prefix}MovieReadOnly, but not in {prefix}Movie"
    )
    assert repr(helpers.issubtype(r, s, Movie, MovieNotRequired)) == (
        f"{prefix}Movie is not a subtype of {prefix}MovieNotRequired because:\n"
        f"  key year is required in {prefix}Movie, but not in {prefix}MovieNotRequired"
    )
    assert repr(helpers.issubtype(r, s, Movie, MovieClosed)) == (
        f"{prefix}Movie is not a subtype of {prefix}MovieClosed because:\n"
        f"  every other key is read-only in {prefix}Movie, but not in {prefix}MovieClosed"
    )
    assert repr(helpers.issubtype(r, s, MovieBoolYear, Movie)) == (
        f"{prefix}MovieBoolYear is not a subtype of {prefix}Movie because:\n"
        "  key year: builtins->bool is not the same type as builtins->int because:\n"
        "    builtins->int is not a subtype of builtins->bool because:\n"
        "      builtins->object is not a subtype of builtins->bool"
    )
    assert repr(helpers.issubtype(r, s, MovieReadOnly, MovieReadOnlyBool)) == (
        f"{prefix}MovieReadOnly is not a subtype of {prefix}MovieReadOnlyBool because:\n"
        "  key year: builtins->int is not a subtype of builtins->bool because:\n"
        "    builtins->object is not a subtype of builtins->bool"
    )
    assert (
        repr(helpers.issubtype(r, s, int, Movie))
        == f"cannot compare non-TypedDict builtins->int to TypedDict {prefix}Movie"
    )
