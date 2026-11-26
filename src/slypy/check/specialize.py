from __future__ import annotations

import dataclasses
from functools import cache
import typing
from slypy import metatypes as m
from slypy import constants


# A type arg that is left out is the default of its type var, or else `Any` - so a bare `X` is `X[Any]`
@typing.overload
def with_defaults(
    r: m.Registry, t: m.ClassSpecialized | m.ProtocolSpecialized
) -> m.ClassSpecialized | m.ProtocolSpecialized: ...
@typing.overload
def with_defaults(r: m.Registry, t: m.ClassOrProtocolN) -> m.ClassOrProtocolN: ...
def with_defaults(r: m.Registry, t: m.ClassOrProtocolN) -> m.ClassOrProtocolN:
    origin, args = (t.t, t.bound) if isinstance(t, m.ClassSpecialized | m.ProtocolSpecialized) else (t, ())
    type_vars = r.get(origin).type_vars
    if len(args) >= len(type_vars):
        return t
    for type_var in type_vars[len(args) :]:
        # A default can mention the type vars before it
        f = _make_specializer(type_vars[: len(args)], _bare_as(origin, args))
        args = (*args, constants.ANY if type_var.default is None else m.walk(type_var.default, f))
    return _bare_as(origin, args).with_position(t)


def bare_as_generic(
    r: m.Registry,
    t: m.ClassOrProtocolN | m.Tuple | m.TypeVar | m.Callable,
) -> tuple[m.ClassOrProtocolN | m.Tuple | m.TypeVar | m.Callable, tuple[m.TypeVar, ...]]:
    if isinstance(t, m.ClassName | m.ProtocolName) and (type_vars := r.get(t).type_vars):
        return _bare_as(t, type_vars), type_vars
    return t, ()


def _bare_as(
    t: m.ClassName | m.ProtocolName,
    bound: tuple[m.MetaType, ...],
) -> m.ClassSpecialized | m.ProtocolSpecialized:
    if isinstance(t, m.ClassName):
        return m.ClassSpecialized(t, bound, position=t.position)
    return m.ProtocolSpecialized(t, bound, position=t.position)


@typing.overload
def specialize(r: m.Registry, cls: m.ClassSpecialized) -> m.Class: ...
@typing.overload
def specialize(r: m.Registry, cls: m.ProtocolSpecialized) -> m.Protocol: ...
def specialize(r: m.Registry, cls: m.ClassSpecialized | m.ProtocolSpecialized) -> m.Class | m.Protocol:
    t = r.get(cls.t)
    f = _make_specializer(t.type_vars, cls)
    return dataclasses.replace(
        t,
        name=cls,  # type: ignore[arg-type]
        fields=tuple(m.walk(field, f) for field in t.fields),
        bases=tuple(m.walk(base, f) for base in t.bases),  # type: ignore[misc]
        type_vars=(),
    )


def specialize_fn(r: m.Registry, fn: m.FnSpecialized) -> m.Callable:
    t = r.get(fn.t)
    f = _make_specializer(t.type_vars, fn)
    return dataclasses.replace(
        t,
        parameters=t.parameters
        if isinstance(t.parameters, m.AnyParameters)
        else tuple(dataclasses.replace(p, t=m.walk(p.t, f)) for p in t.parameters),
        returns=m.walk(t.returns, f),
        type_vars=(),
    )


def specialize_method(
    r: m.Registry,
    cls: m.ClassSpecialized | m.ProtocolSpecialized,
    fn: m.Callable,
) -> m.Callable:
    return m.walk(fn, _make_specializer(r.get(cls.t).type_vars, cls))


@cache
def _make_specializer(
    type_vars: tuple[m.TypeVar, ...], t: m.ClassSpecialized | m.ProtocolSpecialized | m.FnSpecialized
) -> typing.Callable[[m.MetaType | m.Named], m.MetaType | m.Named]:
    map = dict(zip(type_vars, t.bound, strict=True))
    if not isinstance(t, m.FnSpecialized):
        map[m.self_typevar(t.t)] = m.self_typevar(t)  # which is not the `Self` that a type arg mentions

    def f(u: m.MetaType | m.Named) -> m.MetaType | m.Named:
        if isinstance(u, m.TypeVar) and u in map:
            return map[u].with_position(u)
        if isinstance(u, m.Type) and isinstance(u.t, m.TypeVar) and isinstance(map.get(u.t), m.Any):
            return m.TypeAny(position=u.position)  # eg: `type[T]` of a bare generic
        return u

    return f
