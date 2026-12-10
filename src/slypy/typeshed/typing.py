# https://leontrolski.github.io/protocol.html
from __future__ import annotations

import typing

T_co = typing.TypeVar("T_co", covariant=True)
K = typing.TypeVar("K")
V_co = typing.TypeVar("V_co", covariant=True)


class Iterator(typing.Protocol[T_co]):
    def __next__(self) -> T_co: ...
    def __iter__(self) -> Iterator[T_co]: ...


class Iterable(typing.Protocol[T_co]):
    def __iter__(self) -> Iterator[T_co]: ...


class Mapping(typing.Generic[K, V_co]):
    def __getitem__(self, key: K, /) -> V_co: ...  # type: ignore[empty-body]
    def __len__(self) -> int: ...  # type: ignore[empty-body]
    def __iter__(self) -> Iterator[K]: ...  # type: ignore[empty-body]


class _TypedDict(Mapping[str, V_co], typing.Generic[V_co]):
    # `concrete` will override this
    def __init__(self, **kwargs: V_co) -> None: ...
    def copy(self) -> typing.Self: ...  # type: ignore[empty-body]
