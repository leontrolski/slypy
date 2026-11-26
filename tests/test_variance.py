from __future__ import annotations
from typing import Callable, cast


class Invariant[T]:
    t: T


class Covariant[T]: ...


type ContraVariant[T] = Callable[[T], int]


_list_1: list[int] = cast(list[int], None)
_list_2: list[int | str] = cast(list[int], None)  # type: ignore[assignment]
_list_3: list[int] = cast(list[int | str], None)  # type: ignore[assignment]
_invariant_1: Invariant[int] = cast(Invariant[int], None)
_invariant_2: Invariant[int | str] = cast(Invariant[int], None)  # type: ignore[assignment]
_invariant_3: Invariant[int] = cast(Invariant[int | str], None)  # type: ignore[assignment]
_covariant_1: Covariant[int] = cast(Covariant[int], None)
_covariant_2: Covariant[int | str] = cast(Covariant[int], None)
_covariant_3: Covariant[int] = cast(Covariant[int | str], None)  # type: ignore[assignment]
_contravariant_1: ContraVariant[int] = cast(ContraVariant[int], None)
_contravariant_2: ContraVariant[int | str] = cast(ContraVariant[int], None)  # type: ignore[assignment]
_contravariant_3: ContraVariant[int] = cast(ContraVariant[int | str], None)
