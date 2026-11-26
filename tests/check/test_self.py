from __future__ import annotations
from typing import Callable, Protocol, Self, cast
from slypy import metatypes as m

import pytest
from slypy.typeshed import builtins
from tests import helpers


class A: ...


class SelfClone:
    def clone(self) -> Self:
        return self


class SelfCloneChild(SelfClone): ...


class CloneOwn:
    def clone(self) -> CloneOwn:
        return self


class CloneOwnChild(CloneOwn): ...


class CloneOther:
    def clone(self) -> A:
        return A()


class SelfMerge:
    def merge(self, other: Self) -> Self:
        return self


class SelfMergeChild(SelfMerge): ...


class MergeObject:
    def merge(self, other: object) -> MergeObject:
        return self


class MergeInt:
    def merge(self, other: int) -> MergeInt:
        return self


class SelfMake:
    @classmethod
    def make(cls) -> Self:
        return cls()


class SelfMakeChild(SelfMake): ...


class MakeOther:
    @classmethod
    def make(cls) -> A:
        return A()


class SelfKind:
    def kind(self) -> type[Self]:
        return type(self)


class SelfKindChild(SelfKind): ...


class SelfTypeArg:
    def check(self, kind: type[Self]) -> Self:
        return self


class SelfTypeArgChild(SelfTypeArg): ...


class SelfPair:
    def pair[T](self, x: T) -> tuple[Self, T]:
        return self, x


class SelfPairChild(SelfPair): ...


class SelfBound:
    def same[T: Self](self, x: T) -> T:
        return x


class SelfBoundChild(SelfBound): ...


class SelfBoundOther: ...


class KindOther:
    def kind(self) -> type[A]:
        return A


class SelfAttr:
    next: Self | None


class AttrOwn:
    next: AttrOwn | None


class AttrOther:
    next: A | None


class SelfBox[T]:
    def get(self) -> T: ...  # type: ignore[empty-body]

    def clone(self) -> Self:
        return self


class ProtocolSelfClone(Protocol):
    def clone(self) -> Self: ...


class ProtocolSelfCloneMerge(Protocol):
    def clone(self) -> Self: ...

    def merge(self, other: Self) -> Self: ...


class ProtocolCloneParent(Protocol):
    def clone(self) -> SelfClone: ...


class ProtocolCloneChild(Protocol):
    def clone(self) -> SelfCloneChild: ...


class ProtocolSelfMerge(Protocol):
    def merge(self, other: Self) -> Self: ...


class ProtocolMergeParent(Protocol):
    def merge(self, other: SelfMerge) -> SelfMerge: ...


class ProtocolSelfMake(Protocol):
    @classmethod
    def make(cls) -> Self: ...


class ProtocolSelfKind(Protocol):
    def kind(self) -> type[Self]: ...


class ProtocolSelfAttr(Protocol):
    next: Self | None


class ProtocolBoxClone[T](Protocol):
    def clone(self) -> SelfBox[T]: ...


# result: b = cast(a, None)
_self_1: ProtocolSelfClone = cast(SelfClone, None)
_self_2: ProtocolSelfClone = cast(SelfCloneChild, None)
_self_3: ProtocolSelfClone = cast(CloneOwn, None)
_self_4: ProtocolSelfClone = cast(CloneOwnChild, None)  # type: ignore[assignment]
_self_5: ProtocolSelfClone = cast(CloneOther, None)  # type: ignore[assignment]
_self_6: ProtocolCloneParent = cast(SelfClone, None)
_self_7: ProtocolCloneParent = cast(SelfCloneChild, None)
_self_8: ProtocolCloneChild = cast(SelfCloneChild, None)
_self_9: ProtocolCloneChild = cast(SelfClone, None)  # type: ignore[assignment]
_self_10: ProtocolSelfMerge = cast(SelfMerge, None)
_self_11: ProtocolSelfMerge = cast(SelfMergeChild, None)
_self_12: ProtocolSelfMerge = cast(MergeObject, None)
_self_13: ProtocolSelfMerge = cast(MergeInt, None)  # type: ignore[assignment]
_self_14: ProtocolMergeParent = cast(SelfMerge, None)
_self_15: ProtocolMergeParent = cast(SelfMergeChild, None)  # type: ignore[assignment]
_self_16: ProtocolSelfMake = cast(SelfMake, None)
_self_17: ProtocolSelfMake = cast(SelfMakeChild, None)
_self_18: ProtocolSelfMake = cast(MakeOther, None)  # type: ignore[assignment]
_self_19: ProtocolSelfKind = cast(SelfKind, None)
_self_20: ProtocolSelfKind = cast(KindOther, None)  # type: ignore[assignment]
_self_21: ProtocolSelfAttr = cast(SelfAttr, None)
_self_22: ProtocolSelfAttr = cast(AttrOwn, None)
_self_23: ProtocolSelfAttr = cast(AttrOther, None)  # type: ignore[assignment]
_self_24: ProtocolBoxClone[int] = cast(SelfBox[int], None)
_self_25: ProtocolBoxClone[str] = cast(SelfBox[int], None)  # type: ignore[assignment]
_self_26: ProtocolSelfClone = cast(ProtocolSelfClone, None)
_self_27: ProtocolSelfClone = cast(ProtocolSelfCloneMerge, None)
_self_28: ProtocolSelfCloneMerge = cast(ProtocolSelfClone, None)  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (SelfClone, ProtocolSelfClone, True),
        (SelfCloneChild, ProtocolSelfClone, True),
        (CloneOwn, ProtocolSelfClone, True),
        (CloneOwnChild, ProtocolSelfClone, False),
        (CloneOther, ProtocolSelfClone, False),
        (SelfClone, ProtocolCloneParent, True),
        (SelfCloneChild, ProtocolCloneParent, True),
        (SelfCloneChild, ProtocolCloneChild, True),
        (SelfClone, ProtocolCloneChild, False),
        (SelfMerge, ProtocolSelfMerge, True),
        (SelfMergeChild, ProtocolSelfMerge, True),
        (MergeObject, ProtocolSelfMerge, True),
        (MergeInt, ProtocolSelfMerge, False),
        (SelfMerge, ProtocolMergeParent, True),
        (SelfMergeChild, ProtocolMergeParent, False),
        (SelfMake, ProtocolSelfMake, True),
        (SelfMakeChild, ProtocolSelfMake, True),
        (MakeOther, ProtocolSelfMake, False),
        (SelfKind, ProtocolSelfKind, True),
        (KindOther, ProtocolSelfKind, False),
        (SelfAttr, ProtocolSelfAttr, True),
        (AttrOwn, ProtocolSelfAttr, True),
        (AttrOther, ProtocolSelfAttr, False),
        (SelfBox[int], ProtocolBoxClone[int], True),
        (SelfBox[int], ProtocolBoxClone[str], False),
        (ProtocolSelfClone, ProtocolSelfClone, True),
        (ProtocolSelfCloneMerge, ProtocolSelfClone, True),
        (ProtocolSelfClone, ProtocolSelfCloneMerge, False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_self_e2e(a: m.MetaType, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.NoneType, builtins.int, builtins.str, builtins.object)
    actual = helpers.issubtype(r, s, a, b)
    assert (actual is None) == expected, repr(actual)


# result: b = cast(a, None)
_self_method_1: Callable[[], SelfClone] = SelfClone().clone
_self_method_2: Callable[[], SelfCloneChild] = SelfCloneChild().clone
_self_method_3: Callable[[], SelfCloneChild] = SelfClone().clone  # type: ignore[assignment]
_self_method_4: Callable[[SelfCloneChild], SelfCloneChild] = SelfCloneChild.clone
_self_method_5: Callable[[SelfClone], SelfCloneChild] = SelfCloneChild.clone  # type: ignore[assignment]
_self_method_6: Callable[[SelfMerge], SelfMerge] = SelfMerge().merge
_self_method_7: Callable[[SelfMerge], SelfMergeChild] = SelfMergeChild().merge  # type: ignore[assignment]
_self_method_8: Callable[[], SelfMakeChild] = SelfMakeChild.make
_self_method_9: Callable[[], SelfMakeChild] = SelfMake.make  # type: ignore[assignment]
_self_method_10: Callable[[], SelfMakeChild] = SelfMakeChild().make
_self_method_11: Callable[[], type[SelfKind]] = SelfKind().kind
_self_method_12: Callable[[], type[KindOther]] = SelfKind().kind  # type: ignore[assignment]


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (SelfClone, "clone", Callable[[], SelfClone], True),
        (SelfCloneChild, "clone", Callable[[], SelfCloneChild], True),
        (SelfClone, "clone", Callable[[], SelfCloneChild], False),
        (type[SelfCloneChild], "clone", Callable[[SelfCloneChild], SelfCloneChild], True),
        (type[SelfCloneChild], "clone", Callable[[SelfClone], SelfClone], True),
        (type[SelfCloneChild], "clone", Callable[[SelfClone], SelfCloneChild], False),
        (type[SelfKindChild], "kind", Callable[[SelfKindChild], type[SelfKindChild]], True),
        (type[SelfKindChild], "kind", Callable[[SelfKind], type[SelfKind]], True),
        (type[SelfKindChild], "kind", Callable[[SelfKind], type[SelfKindChild]], False),
        (type[SelfTypeArgChild], "check", Callable[[SelfTypeArgChild, type[SelfTypeArg]], SelfTypeArg], True),
        (type[SelfTypeArgChild], "check", Callable[[SelfTypeArg, type[SelfTypeArgChild]], SelfTypeArgChild], False),
        (
            type[SelfPairChild],
            "pair",
            Callable[[SelfPairChild, SelfPairChild], tuple[SelfPairChild, SelfPairChild]],
            True,
        ),
        (type[SelfPairChild], "pair", Callable[[SelfPair, SelfPair], tuple[SelfPair, SelfPair]], True),
        (
            type[SelfPairChild],
            "pair",
            Callable[[SelfPair, SelfPairChild], tuple[SelfPairChild, SelfPairChild]],
            False,
        ),
        (type[SelfBoundChild], "same", Callable[[SelfBoundChild, SelfBoundChild], SelfBoundChild], True),
        (type[SelfBoundChild], "same", Callable[[SelfBound, SelfBound], SelfBound], True),
        (type[SelfBoundChild], "same", Callable[[SelfBoundChild, SelfBound], SelfBoundChild], False),
        (type[SelfBound], "same", Callable[[SelfBound, SelfBoundOther], SelfBoundOther], False),
        (SelfMerge, "merge", Callable[[SelfMerge], SelfMerge], True),
        (SelfMergeChild, "merge", Callable[[SelfMerge], SelfMergeChild], False),
        (type[SelfMakeChild], "make", Callable[[], SelfMakeChild], True),
        (type[SelfMake], "make", Callable[[], SelfMakeChild], False),
        (SelfMakeChild, "make", Callable[[], SelfMakeChild], True),
        (SelfKind, "kind", Callable[[], type[SelfKind]], True),
        (SelfKind, "kind", Callable[[], type[KindOther]], False),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_self_methods(a: m.MetaType, method_name: str, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry()
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)
