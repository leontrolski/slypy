from __future__ import annotations

import dataclasses
from functools import cache
import typing
from slypy import metatypes as m
from slypy import constants
from slypy.check import align


@typing.overload
def specialize(r: m.Registry, cls: m.ClassN) -> m.Class: ...
@typing.overload
def specialize(r: m.Registry, cls: m.ProtocolN) -> m.Protocol: ...
@typing.overload
def specialize(r: m.Registry, cls: m.TypedDictN) -> m.TypedDict: ...
@typing.overload
def specialize(r: m.Registry, cls: m.FnN) -> m.Callable: ...
@typing.overload
def specialize(r: m.Registry, cls: m.ClassN | m.ProtocolN, method: m.Callable) -> m.Callable: ...
def specialize(
    r: m.Registry,
    cls: m.ClassN | m.ProtocolN | m.TypedDictN | m.FnN,
    method: m.Callable | None = None,
) -> m.Class | m.Protocol | m.TypedDict | m.Callable:
    if not m.is_either(cls, m.FnName):
        cls = with_type_var_defaults(r, cls)
    if not isinstance(cls, m.Specialized):  # there is nothing to swap
        return r.get(cls) if method is None else method
    t = r.get(cls.t)
    if isinstance(t, m.Callable) and t.overloads:
        raise NotImplementedError()  # FUTURE: each overload has type vars of its own, which of them are these?
    f = _make_specializer(t.type_vars, cls)
    if m.is_specialized(cls, m.FnName):
        return m.walk(dataclasses.replace(t, type_vars=()), f)
    if method is None:
        return m.walk(dataclasses.replace(t, name=cls, type_vars=()), f)  # type: ignore[arg-type]
    return m.walk(method, f)


@typing.overload
def with_type_var_defaults(r: m.Registry, t: m.ClassN | m.ProtocolN) -> m.ClassN | m.ProtocolN: ...
@typing.overload
def with_type_var_defaults(r: m.Registry, t: m.TypedDictN) -> m.TypedDictN: ...
def with_type_var_defaults(
    r: m.Registry, t: m.ClassN | m.ProtocolN | m.TypedDictN
) -> m.ClassN | m.ProtocolN | m.TypedDictN:
    if isinstance(t, m.Specialized):
        origin, args, is_bare = t.t, t.bound, False
    else:
        origin, args, is_bare = t, m.Tuple.make(), True

    type_vars = r.get(origin).type_vars
    if len(args.prefix) >= len(type_vars) or args.many is not None:
        return t

    bound = len(args.prefix)  # how many of `type_vars` are what `args` is so far
    for type_var in type_vars[bound:]:
        f = _make_specializer(type_vars[:bound], m.Specialized.make(origin, args))  # could mention previous
        if not isinstance(type_var, m.TypeVarTuple):
            any_ = constants.ANY if isinstance(type_var, m.TypeVar) else constants.ANY_PARAMS  # `...`
            args = args.concat(m.Tuple.make((any_ if type_var.default is None else m.walk(type_var.default, f),)))
            bound += 1
        elif is_bare:  # otherwise it is whichever args are left over, which could be none of them
            args = args.concat(
                m.Tuple.make((), constants.ANY) if type_var.default is None else m.walk(type_var.default, f)
            )
            bound += 1

    return m.Specialized.make(origin, args, position=t.position)


@cache
def _make_specializer(
    type_vars: tuple[m.TypeVar | m.TypeVarTuple | m.ParamSpec, ...],
    t: m.Specialized,
) -> typing.Callable[
    [m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec],
    m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec,
]:
    bound = align.align_type_vars(type_vars, t.bound)
    map: dict[m.TypeVar | m.TypeVarTuple | m.ParamSpec, m.MetaType] = dict(zip(type_vars, bound, strict=True))
    if m.is_specialized(t, m.ClassName) or m.is_specialized(t, m.ProtocolName):
        map[m.self_typevar(t.t)] = m.self_typevar(t)  # which is not the `Self` that a type arg mentions

    def f(
        u: m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec,
    ) -> m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec:
        if isinstance(u, m.TypeVar | m.TypeVarTuple | m.ParamSpec) and u in map:
            return map[u].with_position(u)
        if isinstance(u, m.Type) and isinstance(u.t, m.TypeVar) and isinstance(map.get(u.t), m.Any):
            return m.TypeAny(position=u.position)  # eg: `type[T]` of a bare generic
        return u

    return f
