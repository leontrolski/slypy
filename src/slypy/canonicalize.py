from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
import typing
from slypy import helpers, metatypes as m
from slypy import constants


def make_union(ts: Iterable[m.MetaType], position: helpers.Position) -> m.MetaType:
    members = _flatten(ts, m.Union)
    members = _absorb(members)
    if len(members) == 1:
        return next(iter(members))
    return m.Union(frozenset(members), position=position)


def make_intersection(ts: Iterable[m.MetaType], position: helpers.Position) -> m.MetaType:
    members = {u for u in _flatten(ts, m.Intersection) if u != constants.OBJECT}
    for u in members:
        if isinstance(u, m.Union):
            others = members - {u}
            distributed = set[m.MetaType]()
            for v in u.ts:
                dist = make_intersection((*others, v), position)
                distributed.update(dist.ts if isinstance(dist, m.Union) else {dist})
            return make_union(distributed, position)
    if len(members) == 1:
        return next(iter(members))
    if not members:
        return replace(constants.OBJECT, position=position)
    return m.Intersection(frozenset(members), position=position)


def make_not(t: m.MetaType, position: helpers.Position) -> m.MetaType:
    t = _normalize(t)
    if isinstance(t, m.Not):
        return t.t
    if isinstance(t, m.Any | m.Unknown | m.Error):
        return t
    if t == constants.OBJECT:
        return m.Union(frozenset(), position=position)
    if isinstance(t, m.Union):
        return make_intersection((make_not(u, position) for u in t.ts), position)
    if isinstance(t, m.Intersection):
        return make_union((make_not(u, position) for u in t.ts), position)
    return m.Not(t, position=position)


def make_type(t: m.MetaType, position: helpers.Position) -> m.MetaType:
    t = _normalize(t)
    if isinstance(t, m.Any):
        return m.TypeAny(position=position)
    if isinstance(t, m.Unknown | m.Error):
        return t
    if m.is_either(t, m.ClassName | m.ProtocolName | m.TypedDictName) or isinstance(
        t, m.TypeVar | m.Tuple | m.Callable | m.TypeAlias
    ):
        return m.Type(t, position=position)
    if isinstance(t, m.Union):
        return make_union((make_type(u, position) for u in t.ts), position)
    if isinstance(t, m.Intersection):
        return make_intersection((make_type(u, position) for u in t.ts), position)
    if isinstance(t, m.Not):
        return make_intersection(
            (m.Type(constants.OBJECT), make_not(make_type(t.t, position), position)),
            position,
        )
    return m.Error(f"Invalid arg: {t} for type()")


def _expand(r: m.Registry, t: m.MetaType) -> m.MetaType:
    if isinstance(t, m.TypeAlias):
        return _expand(r, r.get(t))
    if isinstance(t, m.Union):
        return m.Union(frozenset(_expand(r, u) for u in t.ts), position=t.position)
    if isinstance(t, m.Intersection):
        return m.Intersection(frozenset(_expand(r, u) for u in t.ts), position=t.position)
    if isinstance(t, m.Not):
        return m.Not(_expand(r, t.t), position=t.position)
    return t


def _normalize(t: m.MetaType) -> m.MetaType:
    if isinstance(t, m.Union):
        return make_union(t.ts, t.position)
    if isinstance(t, m.Intersection):
        return make_intersection(t.ts, t.position)
    if isinstance(t, m.Not):
        return make_not(t.t, t.position)
    if isinstance(t, m.Type):
        return make_type(t.t, t.position)
    return t


def _flatten[T: m.Union | m.Intersection](ts: Iterable[m.MetaType], kind: type[T]) -> set[m.MetaType]:
    members = set[m.MetaType]()
    for u in ts:
        u = _normalize(u)
        if isinstance(u, kind):
            members.update(u.ts)
        else:
            members.add(u)
    return members


def _absorb(members: set[m.MetaType]) -> set[m.MetaType]:
    # `X | (X & Y)` is `X`. Dropping those keeps negation order-independent once intersections distribute.
    def subsumed(u: m.MetaType) -> bool:
        if not isinstance(u, m.Intersection):
            return False
        return any((v.ts < u.ts) if isinstance(v, m.Intersection) else v in u.ts for v in members if v != u)

    return {u for u in members if not subsumed(u)}


# Helper


Passthrough = (
    m.Literal  #
    | m.Error
    | m.ClassName
    | m.ProtocolName
    | m.TypedDictName
    | m.FnName
    | m.Specialized
    | m.TypeAlias
    | m.TypeAny
    | m.Callable
    | m.TypeVar
    | m.Unknown
    | m.Any
    | m.GetAttr
    | m.LiteralString
    | m.NoReturn
    | m.TypeIs
    | m.TypeGuard
    | m.Params
    | m.Concatenate
)


def canonicalize(r: m.Registry, t: m.MetaType) -> m.MetaType:
    """Canonicalize type, useful for serialized types of unknown provenance.

    Any concrete MetaType can be rewritten as:

        Union[
            Intersection[...],
            Intersection[...],
            ...
        ]

    with each intersection containing only base types, flattened,
    and duplicates/subsumed types removed.

    This is the canonical Disjunctive Normal Form.
    """
    if isinstance(t, Passthrough):
        return t
    if isinstance(t, m.Tuple):
        prefix = tuple(canonicalize(r, u) for u in t.prefix)
        suffix = tuple(canonicalize(r, u) for u in t.suffix)
        many = t.many if isinstance(t.many, m.TypeVarTuple | None) else canonicalize(r, t.many)
        return m.Tuple.make(prefix, many, suffix, position=t.position)
    if isinstance(t, m.Type):
        # Note: we can't recursively expand `TypeAlias`s as they could contain recursive references.
        return m.Type.make(_expand(r, t.t), position=t.position)
    if isinstance(t, m.Not):
        return m.Not.make(canonicalize(r, t.t), position=t.position)
    if isinstance(t, m.Union):
        return m.Union.make(*(canonicalize(r, u) for u in t.ts), position=t.position)
    if isinstance(t, m.Intersection):
        return m.Intersection.make(*(canonicalize(r, u) for u in t.ts), position=t.position)
    typing.assert_never(t)
