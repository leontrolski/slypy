from __future__ import annotations

import dataclasses
import typing
from slypy import constants, metatypes as m
from slypy.check import solve, specialize


@dataclasses.dataclass(frozen=True)
class ConcreteField:
    t: m.MetaTypeNoFnName
    t_set: m.MetaType | None = None
    readonly: bool = False
    unbound: bool = False  # is an unbound method on a class


@dataclasses.dataclass(frozen=True)
class Concrete:
    name: m.ClassOrProtocolN | m.Tuple
    mro: list[m.ClassOrProtocolN] = dataclasses.field()
    attributes: dict[str, ConcreteField]


def concrete(
    r: m.Registry,
    t: m.ClassOrProtocolN | m.Tuple | m.TypeVar | m.Type | m.FnName | m.FnSpecialized | m.Callable,
    *,
    # for protocol, `self` is whatever implements it
    t_self: m.ClassOrProtocolN | m.Tuple | m.Type | m.TypeVar | None = None,
) -> Concrete:
    name, type_vars, is_type, call = t, tuple[m.TypeVar, ...](), False, None
    if isinstance(name, m.Type):
        if isinstance(name.t, m.TypeAlias):
            resolved = m.Type.make(r.get(name.t))
            if not isinstance(resolved, m.Type):
                raise NotImplementedError()  # FUTURE: a union or `Any` as what the alias is
            return concrete(r, resolved, t_self=t_self)
        [name, type_vars], is_type = specialize.bare_as_generic(r, name.t), True
    if isinstance(name, m.FnName | m.FnSpecialized | m.Callable):
        name, call = constants.FUNCTION_TYPE, as_callable(r, name)

    if t_self is None:
        t_self = name

    while isinstance(name, m.TypeVar):
        bound = name.bound
        if isinstance(bound, tuple):
            raise NotImplementedError()  # FUTURE: as the bound of a type var, otherwise see `subtype._narrowed`
        while isinstance(bound, m.TypeAlias):
            bound = r.get(bound)
        if isinstance(bound, m.Type | m.FnName | m.FnSpecialized | m.Callable) and not is_type:
            return concrete(r, bound)  # FUTURE: with the type var as `t_self`
        if not isinstance(bound, m.ClassOrProtocolN | m.Tuple | m.TypeVar):
            raise NotImplementedError()  # FUTURE: a union or `Any` as the bound
        name = bound

    mro = _mro(r, name)
    attributes: dict[str, ConcreteField | None] = {}
    for cls in mro:
        for field in cls.fields:
            if field.name not in attributes:
                attributes[field.name] = _field_to_attribute(r, cls, field, t_self, is_type, type_vars)

    if call is not None:
        if is_type and not isinstance(call.parameters, m.AnyParameters):
            self = m.Parameter(kind=m.ParameterKind.POSITIONAL_ONLY, name=None, t=call)
            call = dataclasses.replace(call, parameters=(self, *call.parameters))
        attributes["__call__"] = ConcreteField(call, readonly=True, unbound=is_type)

    _update_tuple_methods(name, mro, attributes)
    return Concrete(name, [cls.name for cls in mro], {k: v for k, v in attributes.items() if v is not None})


def as_callable(r: m.Registry, t: m.MetaType) -> m.Callable | None:
    if isinstance(t, m.Callable):
        return t
    if isinstance(t, m.FnName):
        return r.get(t)
    if isinstance(t, m.FnSpecialized):
        return specialize.specialize_fn(r, t)
    if isinstance(t, m.Type):
        return _make_init(r, t)  # calling a class object constructs an instance
    if isinstance(t, m.TypeAny):
        return m.Callable(parameters=m.AnyParameters(), returns=m.Any(position=t.position))
    if isinstance(t, m.ClassOrProtocolN):
        call = concrete(r, t).attributes.get("__call__")
        if call is not None and isinstance(call.t, m.Callable):
            return call.t
    return None


def as_literal_union(r: m.Registry, a: m.MetaType) -> m.Union | m.Literal | None:
    if isinstance(a, m.ClassName):
        if a == constants.NONE_TYPE:
            return constants.NONE
        if a == constants.BOOL:
            return typing.cast(m.Union, m.Union.make(constants.TRUE, constants.FALSE))
        if constants.ENUM in (cls := concrete(r, a)).mro:
            enum_values = (
                field.t
                for field in cls.attributes.values()
                if isinstance(field.t, m.Literal) and isinstance(field.t.value, m.EnumValue)
            )
            return typing.cast(m.Union | m.Literal, m.Union.make(*enum_values))
    return None


def _mro(
    r: m.Registry,
    t: m.ClassOrProtocolN | m.Tuple,
) -> list[m.Class | m.Protocol]:
    classes: dict[m.ClassName | m.ProtocolName, m.Class | m.Protocol] = {}
    mros: dict[m.ClassOrProtocolN | m.Tuple, list[m.ClassName | m.ProtocolName]] = {}

    def linearize(t: m.ClassOrProtocolN | m.Tuple) -> list[m.ClassName | m.ProtocolName]:
        if t in mros:
            return mros[t]
        cls: m.Class | m.Protocol
        origin: m.ClassName | m.ProtocolName
        u = (
            m.ClassSpecialized(
                constants.TUPLE,
                (m.Union.make(*(t.ts if isinstance(t.ts, tuple) else (t.ts,)), position=t.position),),
                position=t.position,
            )
            if isinstance(t, m.Tuple)
            else specialize.with_defaults(r, t)
        )
        if isinstance(u, m.ClassSpecialized | m.ProtocolSpecialized):
            cls, origin = specialize.specialize(r, u), u.t
        else:
            cls, origin = r.get(u), u
        classes.setdefault(origin, cls)
        sequences = [linearize(base) for base in cls.bases]
        sequences.append([s[0] for s in sequences])
        mros[t] = [origin]
        while any(sequences):
            heads = (s[0] for s in sequences if s)
            candidate = next(head for head in heads if all(head not in other[1:] for other in sequences))
            mros[t].append(candidate)
            sequences = [s[1:] if s and s[0] == candidate else s for s in sequences]
        return mros[t]

    return [classes[origin] for origin in linearize(t)]


def _field_to_attribute(
    r: m.Registry,
    cls: m.Class | m.Protocol,
    field: m.Field,
    t_self: m.ClassOrProtocolN | m.Tuple | m.Type | m.TypeVar,
    is_type: bool,
    type_vars: tuple[m.TypeVar, ...],
) -> ConcreteField | None:
    u: m.MetaTypeNoFnName
    unbound = False

    self_type: m.MetaType = t_self  # what `Self` is - for methods, gets converted to a `TypeVar`
    receiver: m.MetaType = t_self  # what methods are called with

    def bind_self(u: m.MetaType | m.Named) -> m.MetaType | m.Named:
        return self_type.with_position(u) if u == m.self_typevar(cls.name) else u

    t = field.t
    if isinstance(t, m.Method):
        if t.kind == "property" and is_type:
            return None  # FUTURE: the `property` itself
        if t.kind == "classmethod":
            receiver = m.TypeAny() if isinstance(t_self, m.Type) else m.Type.make(t_self)

        fn = r.get(t.fn)
        if isinstance(cls.name, m.ClassSpecialized | m.ProtocolSpecialized):
            fn = specialize.specialize_method(r, cls.name, fn)
        first, rest = _params(fn)
        if t.kind == "method" and is_type:
            unbound = True
            self_type = m.self_typevar(cls.name)
            if isinstance(first.t, m.Unknown):  # not annotated
                first = dataclasses.replace(first, t=self_type.with_position(first.t))
                fn = dataclasses.replace(fn, parameters=(first, *rest))
            fn = dataclasses.replace(fn, type_vars=(*fn.type_vars, self_type))
        elif t.kind != "staticmethod":
            if first.t == receiver or isinstance(first.t, m.Unknown):
                fn = dataclasses.replace(fn, parameters=rest)
            else:
                # TODO: no idea how this bit works really
                fn_bound = _bind_weird_self(r, m.walk(fn, bind_self), receiver)
                if fn_bound is None and not isinstance(cls, m.Protocol):
                    return None
                fn = fn_bound or dataclasses.replace(fn, parameters=rest)  # a protocol still asks for it
        t = fn.returns if t.kind == "property" else fn  # reading a property calls it
    elif is_type and not field.class_var:
        return None

    if isinstance(t, m.FnName):
        u = r.get(t)
    elif isinstance(t, m.FnSpecialized):
        u = specialize.specialize_fn(r, t)
    else:
        u = t

    u = m.walk(u, bind_self)
    t_set = None if field.t_set is None else m.walk(field.t_set, bind_self)

    if type_vars and isinstance(u, m.Callable):
        u = dataclasses.replace(u, type_vars=(*type_vars, *u.type_vars))

    return ConcreteField(u, t_set, field.readonly or (field.class_var and not is_type), unbound)


def _params(fn: m.Callable) -> tuple[m.Parameter, tuple[m.Parameter, ...]]:
    if isinstance(fn.parameters, m.AnyParameters):
        return m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="BAD_ANY", t=constants.UNKNOWN), ()
    if not fn.parameters:
        return m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="BAD_NO_SELF", t=constants.UNKNOWN), ()
    first = fn.parameters[0]
    if first.kind is m.ParameterKind.VAR_POSITIONAL:
        return dataclasses.replace(first, kind=m.ParameterKind.POSITIONAL_ONLY), fn.parameters
    return first, fn.parameters[1:]


def _bind_weird_self(r: m.Registry, fn: m.Callable, t_self: m.MetaType) -> m.Callable | None:
    from slypy.check import subtype

    first, rest = _params(fn)
    with subtype._saw(t_self, first.t) as seen:
        if seen:
            return dataclasses.replace(fn, parameters=rest)
        mentioned = tuple(t for t in fn.type_vars if solve.mentions(first.t, {t}))
        bound = dataclasses.replace(fn, parameters=rest, type_vars=tuple(t for t in fn.type_vars if t not in mentioned))
        solved = solve.solve(
            r,
            m.Callable(parameters=(first,), returns=bound, type_vars=mentioned),
            lambda unsolved: subtype._issubtype(r, t_self, _params(unsolved)[0].t),
        )
    if isinstance(solved, m.NotIsSubType) or not isinstance(solved.returns, m.Callable):
        return None
    return solved.returns


def _make_init(r: m.Registry, cls: m.Type) -> m.Callable | None:
    if isinstance(cls.t, m.TypeAlias):
        return as_callable(r, m.Type.make(r.get(cls.t)))
    if isinstance(cls.t, m.Callable):
        return None

    name, type_vars = specialize.bare_as_generic(r, cls.t)

    if type_vars:
        concrete_cls = concrete(r, cls)
        if (init_cls := concrete_cls.attributes.get("__init__")) is not None and isinstance(init_cls.t, m.Callable):
            self = (_params(init_cls.t)[0]).t
            if isinstance(self, m.ClassSpecialized) and self.t == cls.t:
                name = self

    concrete_instance = concrete(r, name)
    if isinstance(concrete_instance.name, m.ProtocolN):
        return None

    if "__new__" in concrete_instance.attributes:
        raise NotImplementedError()  # FUTURE: `__new__`, and the `__call__` of a metaclass

    if (init := concrete_instance.attributes.get("__init__")) is None:
        return None
    if not isinstance(init.t, m.Callable):
        return m.Callable(
            name=m.FnName("slypy->BAD_INIT"),
            type_vars=(),
            parameters=(m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="_", t=constants.UNKNOWN),),
            returns=constants.UNKNOWN,
        )

    return dataclasses.replace(init.t, returns=name, type_vars=(*init.t.type_vars, *type_vars))


def _update_tuple_methods(
    name: m.ClassOrProtocolN | m.Tuple,
    mro: list[m.Class | m.Protocol],
    attributes: dict[str, ConcreteField | None],  # mutated
) -> None:
    for u in (name, *(base for cls in mro for base in cls.bases)):
        if isinstance(u, m.Tuple):
            if isinstance(u.ts, tuple):
                for k, v in attributes.items():
                    if v is None or not isinstance(v.t, m.Callable) or isinstance(v.t.parameters, m.AnyParameters):
                        continue
                    if v.t.name == constants.TUPLE_LEN:
                        returns = m.Literal.make(len(u.ts))
                        attributes[k] = dataclasses.replace(v, t=dataclasses.replace(v.t, returns=returns))
                    if v.t.name == constants.TUPLE_INIT:  # an iterable could be of any length
                        *head, tail = v.t.parameters
                        tail = dataclasses.replace(tail, t=u, has_default=False)
                        attributes[k] = dataclasses.replace(v, t=dataclasses.replace(v.t, parameters=(*head, tail)))
            break
