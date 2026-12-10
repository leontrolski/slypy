from __future__ import annotations

import dataclasses
from dataclasses import replace
import typing
from slypy import constants, metatypes as m
from slypy.check import align, solve, specialize


@dataclasses.dataclass(frozen=True)
class ConcreteField:
    t: m.MetaTypeNoFnName
    t_set: m.MetaType | None = None
    readonly: bool = False
    unbound: bool = False  # is an unbound method on a class


@dataclasses.dataclass(frozen=True)
class ConcreteDict:
    fields: dict[str, m.DictField]
    extra: m.DictField
    kind: typing.Literal["open", "closed", "extra_items"]


def concrete(
    r: m.Registry,
    t: m.ClassN | m.ProtocolN | m.TypedDictN | m.FnN | m.Tuple | m.TypeVar | m.Type | m.Callable,
    *,
    # for protocol, `self` is whatever implements it
    t_self: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple | m.Type | m.TypeVar | None = None,
    add_dunder_call: bool = False,
) -> dict[str, ConcreteField]:
    name, type_vars, is_type, call = t, tuple[m.TypeVar | m.TypeVarTuple | m.ParamSpec, ...](), False, None
    if isinstance(name, m.Type):
        if isinstance(name.t, m.TypeAlias):
            resolved = m.Type.make(r.get(name.t))
            if not isinstance(resolved, m.Type):
                raise NotImplementedError()  # FUTURE: a union or `Any` as what the alias is
            return concrete(r, resolved, t_self=t_self)
        [name, type_vars], is_type = _name_type_vars(r, name.t), True
    if m.is_either(name, m.FnName) or isinstance(name, m.Callable):
        name, call = constants.FUNCTION_TYPE, as_callable(r, name)

    if t_self is None:
        t_self = name

    while isinstance(name, m.TypeVar):
        bound = name.bound
        if isinstance(bound, tuple):
            raise NotImplementedError()  # FUTURE: as the bound of a type var, otherwise see `subtype._narrowed`
        while isinstance(bound, m.TypeAlias):
            bound = r.get(bound)
        if (m.is_either(bound, m.FnName) or isinstance(bound, m.Type | m.Callable)) and not is_type:
            return concrete(r, bound)  # FUTURE: with the type var as `t_self`
        if not (
            m.is_either(bound, m.ClassName | m.ProtocolName | m.TypedDictName) or isinstance(bound, m.Tuple | m.TypeVar)
        ):
            raise NotImplementedError()  # FUTURE: a union or `Any` as the bound
        name = bound

    fields: dict[str, ConcreteField | None] = {}
    for source, cls in _mro(r, name):
        for field in cls.fields:
            if field.name not in fields:  # one that cannot be read still hides those after it
                fields[field.name] = _field_to_attribute(r, source, cls, field, t_self, is_type)
    attributes = {k: v for k, v in fields.items() if v is not None}

    for k, v in attributes.items():
        if type_vars and isinstance(v.t, m.Callable):  # the class object of a bare generic is generic in them
            fn = m.walk_fn(v.t, lambda fn: replace(fn, type_vars=(*type_vars, *fn.type_vars)))
            attributes[k] = replace(v, t=fn)

    if call is not None:
        if is_type and call.parameters != constants.ANY_PARAMS:  # which there is nothing to bind to
            call = replace(call, parameters=align.prepend(call.parameters, call))
        attributes["__call__"] = ConcreteField(call, readonly=True, unbound=is_type)

    if add_dunder_call and isinstance(t, m.Type) and (a_callable := as_callable(r, t)) is not None:
        attributes["__call__"] = ConcreteField(a_callable, readonly=True)  # its `__init__`

    return attributes


def concrete_dict(r: m.Registry, t: m.TypedDictN) -> ConcreteDict:
    cls = specialize.specialize(r, t)
    bases = [concrete_dict(r, base) for base in cls.bases]

    fields = {k: v for base in bases for k, v in base.fields.items()}
    fields |= {field.name: field for field in cls.fields}
    if cls.extra_items is not None:
        return ConcreteDict(fields, cls.extra_items, "extra_items")
    if cls.kind == "closed":
        return ConcreteDict(fields, constants.TYPED_DICT_CLOSED, "closed")
    for base in bases:
        if base.kind != "open":
            return ConcreteDict(fields, base.extra, base.kind)
    return ConcreteDict(fields, constants.TYPED_DICT_OPEN, "open")


def as_class(r: m.Registry, t: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple) -> m.ClassN | m.ProtocolN:
    if isinstance(t, m.Tuple):
        if isinstance(t.each, m.TypeVarTuple):
            item = constants.OBJECT  # we just give up
        else:
            item = m.Union.make(*t.ts, position=t.position)
        return m.Specialized(constants.TUPLE, m.Tuple.make((item,)), position=t.position)
    elif m.is_either(t, m.TypedDictName):
        dict_ = concrete_dict(r, t)
        value = m.Union.make(*(field.t for field in (*dict_.fields.values(), dict_.extra)))
        return m.Specialized(constants.TYPED_DICT, m.Tuple.make((value,)), position=t.position)
    else:
        return t


def as_callable(r: m.Registry, t: m.MetaType) -> m.Callable | None:
    if isinstance(t, m.Callable):
        return t
    if m.is_either(t, m.FnName):
        return specialize.specialize(r, t)
    if isinstance(t, m.Type):
        return _make_init(r, t)  # calling a class object constructs an instance
    if isinstance(t, m.TypeAny):
        return m.Callable(parameters=constants.ANY_PARAMS, returns=m.Any(position=t.position))
    if m.is_either(t, m.ClassName | m.ProtocolName):
        call = concrete(r, t).get("__call__")
        if call is not None and isinstance(call.t, m.Callable):
            return call.t
    return None


def as_literal_union(r: m.Registry, a: m.MetaType) -> m.Union | m.Literal | None:
    if isinstance(a, m.ClassName):
        if a == constants.NONE_TYPE:
            return constants.NONE
        if a == constants.BOOL:
            return typing.cast(m.Union, m.Union.make(constants.TRUE, constants.FALSE))
        if any(cls.name == constants.ENUM for _, cls in _mro(r, a)):
            enum_values = (
                field.t
                for field in concrete(r, a).values()
                if isinstance(field.t, m.Literal) and isinstance(field.t.value, m.EnumValue)
            )
            return typing.cast(m.Union | m.Literal, m.Union.make(*enum_values))
    return None


def _mro(
    r: m.Registry,
    t: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple,
) -> list[tuple[m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple, m.Class | m.Protocol]]:
    classes: dict[
        m.ClassName | m.ProtocolName,
        tuple[m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple, m.Class | m.Protocol],
    ] = {}
    mros: dict[m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple, list[m.ClassName | m.ProtocolName]] = {}

    def linearize(t: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple) -> list[m.ClassName | m.ProtocolName]:
        if t in mros:
            return mros[t]

        u = as_class(r, t)
        origin = u.t if isinstance(u, m.Specialized) else u
        cls = specialize.specialize(r, u)

        if origin not in classes:
            classes[origin] = t, cls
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
    source: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple,
    cls: m.Class | m.Protocol,
    field: m.Field,
    t_self: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple | m.Type | m.TypeVar,
    is_type: bool,
) -> ConcreteField | None:
    t, unbound = field.t, False
    self_var = m.self_typevar(cls.name)
    receiver: m.MetaType = t_self  # what a method is bound to, which for a `classmethod` is the class object
    if isinstance(t, m.Method) and t.kind == "classmethod":
        receiver = m.TypeAny() if isinstance(t_self, m.Type) else m.Type.make(t_self)

    def bind_self(
        u: m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec,
    ) -> m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec:
        return t_self.with_position(u) if u == self_var else u

    def bind(fn: m.Callable) -> m.Callable | None:
        bound = _bind(r, fn, receiver)
        if bound is None and isinstance(cls, m.Protocol):
            return replace(fn, parameters=align.first_rest(fn.parameters)[1])  # a protocol still asks for it
        return bound

    def unbind(fn: m.Callable) -> m.Callable:  # it takes `Self`, which it stays generic in
        first, rest = align.first_rest(fn.parameters)
        if isinstance(first, m.Unknown):  # not annotated
            fn = replace(fn, parameters=align.prepend(rest, self_var.with_position(first)))
        return replace(fn, type_vars=(*fn.type_vars, self_var))

    u: m.MetaType
    if not isinstance(t, m.Method):
        if is_type and not field.class_var:
            return None
        u = m.walk(t, bind_self)
    elif is_type and t.kind == "property":
        return None  # FUTURE: the `property` itself
    else:
        fn = specialize.specialize(r, cls.name, r.get(t.fn))
        fn = _replace_tuple_or_typed_dict_method(r, source, fn)
        if is_type and t.kind == "method":
            fn = m.walk_fn(fn, unbind)
            unbound = True
        else:
            fn = m.walk(fn, bind_self)
            if t.kind != "staticmethod":
                fn_ = m.walk_fn(fn, bind)
                if fn_ is None:
                    return None
                fn = fn_
        u = fn.returns if t.kind == "property" else fn  # reading a property calls it

    if m.is_either(u, m.FnName):
        u = specialize.specialize(r, u)
    t_set = None if field.t_set is None else m.walk(field.t_set, bind_self)
    return ConcreteField(u, t_set, field.readonly or (field.class_var and not is_type), unbound)


def _bind(r: m.Registry, fn: m.Callable, receiver: m.MetaType) -> m.Callable | None:
    """`fn` without its first parameter, which `receiver` is passed as, or `None` when it cannot be."""
    from slypy.check import subtype

    first, rest = align.first_rest(fn.parameters)
    if first == receiver or isinstance(first, m.Unknown):  # not annotated
        return replace(fn, parameters=rest)

    mentioned = tuple(t for t in fn.type_vars if solve.mentions(first, {t}))
    bound = replace(fn, parameters=rest, type_vars=tuple(t for t in fn.type_vars if t not in mentioned))
    solved = solve.solve(
        r,
        m.Callable(parameters=align.prepend(m.Params(), first), returns=bound, type_vars=mentioned),
        lambda r, unsolved: subtype.issubtype(r, receiver, align.first_rest(unsolved.parameters)[0]),
    )

    if isinstance(solved, m.NotIsSubType) or not isinstance(solved.returns, m.Callable):
        return None
    return solved.returns


def _replace_tuple_or_typed_dict_method(
    r: m.Registry,
    source: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple,
    fn: m.Callable,
) -> m.Callable:
    if isinstance(source, m.Tuple) and source.each is None:
        if fn.name == constants.TUPLE_LEN and source.many is None:
            return replace(fn, returns=m.Literal.make(len(source.prefix)))
        if fn.name == constants.TUPLE_INIT:  # an iterable could be of any length
            *head, tail = fn.parameters.positional
            tail = replace(tail, t=source, has_default=False)
            return replace(fn, parameters=replace(fn.parameters, positional=(*head, tail)))
    if m.is_either(source, m.TypedDictName) and fn.name == constants.TYPED_DICT_INIT:
        assert isinstance(fn.parameters, m.Params)
        dict_ = concrete_dict(r, source)
        parameters = replace(
            fn.parameters,
            keyword=tuple(m.Param(f.name, f.t, has_default=not f.required) for f in dict_.fields.values()),
            kwargs=dict_.extra.t if dict_.kind == "extra_items" else None,
        )
        return replace(fn, parameters=parameters)
    return fn


def _make_init(r: m.Registry, cls: m.Type) -> m.Callable | None:
    if isinstance(cls.t, m.TypeAlias):
        return as_callable(r, m.Type.make(r.get(cls.t)))
    if isinstance(cls.t, m.Callable):
        return None
    if m.is_either(cls.t, m.ProtocolName):
        return None

    name, type_vars = _name_type_vars(r, cls.t)
    concrete_cls = concrete(r, cls)
    if (init_cls := concrete_cls.get("__init__")) is None or not isinstance(init_cls.t, m.Callable):
        return constants.BAD_INIT

    inits = list[m.Callable]()
    for fn in init_cls.t.overloads or (init_cls.t,):
        self, _ = align.first_rest(fn.parameters)
        self = self if m.is_specialized(self, m.ClassName) and self.t == cls.t else name
        concrete_instance = concrete(r, self)
        if "__new__" in concrete_instance:
            raise NotImplementedError()  # FUTURE: `__new__`, and the `__call__` of a metaclass
        if (init := concrete_instance.get("__init__")) is None or not isinstance(init.t, m.Callable):
            return constants.BAD_INIT
        init = m.walk_fn(init.t, lambda fn: replace(fn, returns=self, type_vars=(*fn.type_vars, *type_vars)))
        inits.append(init)

    # Each of them only has the overloads that can be bound to what it constructs
    overloads = tuple(_unique(fn for init in inits for fn in init.overloads))
    return replace(inits[0], overloads=overloads)


_unique = dict.fromkeys  # poor man's ordered set


def _name_type_vars(
    r: m.Registry,
    t: m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple | m.TypeVar | m.Callable,
) -> tuple[
    m.ClassN | m.ProtocolN | m.TypedDictN | m.Tuple | m.TypeVar | m.Callable,
    tuple[m.TypeVar | m.TypeVarTuple | m.ParamSpec, ...],
]:
    if isinstance(t, m.ClassName | m.ProtocolName | m.TypedDictName) and (type_vars := r.get(t).type_vars):
        args = m.Tuple.make()
        for v in type_vars:
            if isinstance(v, m.TypeVarTuple):
                args = args.concat(m.Tuple.make((), v))
            elif isinstance(v, m.ParamSpec):
                args = args.concat(m.Tuple.make((m.Concatenate(spec=v),)))
            else:
                args = args.concat(m.Tuple.make((v,)))

        return m.Specialized.make(t, args, position=t.position), type_vars
    return t, ()
