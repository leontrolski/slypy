# https://leontrolski.github.io/protocol.html
from __future__ import annotations

import typing

T_co = typing.TypeVar("T_co", covariant=True)


class Iterator(typing.Protocol[T_co]):
    def __next__(self) -> T_co: ...
    def __iter__(self) -> Iterator[T_co]: ...


class Iterable(typing.Protocol[T_co]):
    def __iter__(self) -> Iterator[T_co]: ...
