from __future__ import annotations

import dataclasses
import typing
from slypy import constants, metatypes as m
from slypy.check import align, concrete, solve, specialize, variance


SimpleConversion = m.GetAttr | m.LiteralString | m.NoReturn | m.TypeIs | m.TypeGuard


def issubtype(r: m.Registry, a: m.MetaType, b: m.MetaType) -> m.NotIsSubType | None:
    if a == b:
        return None
    if (cached := r.cache_get(a, b)) is not None:
        return cached.result
    pending = m.Pending(m.NotIsSubType(a, b, "{a} could be what {b} negates") if isinstance(b, m.Not) else None)
    r.cache_set(a, b, pending)
    out = _issubtype(r, a, b)
    r.cache_set(a, b, out)
    return out


def _issubtype(r: m.Registry, a: m.MetaType, b: m.MetaType) -> m.NotIsSubType | None:
    if isinstance(a, SimpleConversion):
        return issubtype(r, _simple_conversion(r, a), b)
    if isinstance(b, SimpleConversion):
        return issubtype(r, a, _simple_conversion(r, b))
    if m.is_either(a, m.ClassName | m.ProtocolName | m.TypedDictName):  # convert eg: `list` -> `list[Any]`
        a = specialize.with_type_var_defaults(r, a)
    if m.is_either(b, m.ClassName | m.ProtocolName | m.TypedDictName):
        b = specialize.with_type_var_defaults(r, b)

    if isinstance((early := r.solver.return_early(r, a, b)), m.Early):
        return early.result

    if isinstance(a, m.Error):
        return m.NotIsSubType(a, b, "{a} is an Error")
    if isinstance(b, m.Error):
        return m.NotIsSubType(a, b, "{b} is an Error")
    if isinstance(a, m.Any):
        return None
    if isinstance(b, m.Any):
        return None
    if isinstance(a, m.Unknown):
        return m.NotIsSubType(a, b, "{a} is Unknown")
    if isinstance(b, m.Unknown):
        return m.NotIsSubType(a, b, "{b} is Unknown")
    if b == constants.OBJECT:
        return None

    if isinstance(a, m.TypeAlias):
        return issubtype(r, r.get(a), b)
    if isinstance(b, m.TypeAlias):
        return issubtype(r, a, r.get(b))
    if isinstance(a, m.Type) and isinstance(a.t, m.TypeAlias):
        return issubtype(r, m.Type.make(r.get(a.t)), b)
    if isinstance(b, m.Type) and isinstance(b.t, m.TypeAlias):
        return issubtype(r, a, m.Type.make(r.get(b.t)))

    if isinstance(a, m.TypeVar):
        return issubtype_type_var(r, a, b)
    if isinstance(a, m.Type) and isinstance(a.t, m.TypeVar) and a.t.as_many:
        pairs = ((m.swap(a, a.t, v), m.swap(b, a.t, v)) for v in a.t.as_many)
        return _all(a, b, "{a} is not a subtype of {b}", (issubtype(r, u, v) for u, v in pairs))

    if isinstance(a, m.Union):
        return _all(a, b, "union {a} is not a subtype of {b}", (issubtype(r, x, b) for x in a.ts))
    if isinstance(b, m.TypeVar):
        return m.NotIsSubType(a, b, "{a} is not a subtype of type var {b}, which could be any type within its bound")
    if isinstance(b, m.Union):
        out = _any(a, b, "{a} is not a subtype of union {b}", (issubtype(r, a, y) for y in b.ts))
        if out is None:
            return None
        if (
            any(isinstance(u, m.Literal) for u in b.ts)
            and (a_ := concrete.as_literal_union(r, a)) is not None
            and issubtype(r, a_, b) is None
        ):
            return None
        return out
    if isinstance(b, m.Not):
        return issubtype_not(r, a, b)
    if isinstance(a, m.Not):
        if (error := issubtype(r, constants.OBJECT, b)) is not None:
            return m.NotIsSubType(a, b, "{a} is not a subtype of {b}", [error])
        return None
    if isinstance(a, m.Intersection):
        raise NotImplementedError()
    if isinstance(b, m.Intersection):
        raise NotImplementedError()

    if isinstance(a, m.Params | m.Concatenate) and isinstance(b, m.Params | m.Concatenate):
        return issubtype_params(r, a, b)
    if isinstance(a, m.Params | m.Concatenate) or isinstance(b, m.Params | m.Concatenate):
        return m.NotIsSubType(a, b, "cannot compare {a} to {b}, as only one of them is parameters")

    if isinstance(a, m.Literal) and isinstance(b, m.Literal):
        return issubtype_literal(r, a, b)
    if isinstance(a, m.Literal):
        return issubtype_literal_all(r, a, b)
    if isinstance(b, m.Literal):
        if (literal_union := concrete.as_literal_union(r, a)) is not None:
            return issubtype(r, literal_union, b)
        return m.NotIsSubType(a, b, "cannot compare non-literal {a} to literal {b}")

    if m.is_either(b, m.ProtocolName):
        return issubtype_protocol(r, a, b)

    if isinstance(a, m.Type) and isinstance(b, m.TypeAny):
        return None
    if isinstance(a, m.TypeAny) and isinstance(b, m.Type | m.TypeAny):
        return None
    if isinstance(a, m.Type) and isinstance(b, m.Type):
        return issubtype(r, a.t, b.t)
    if isinstance(b, m.Type | m.TypeAny):
        return m.NotIsSubType(a, b, "cannot compare non-type {a} to type {b}")

    if m.is_either(b, m.FnName) or isinstance(b, m.Callable):
        a_callable, b_callable = concrete.as_callable(r, a), concrete.as_callable(r, b)
        if a_callable is None or b_callable is None:
            return m.NotIsSubType(a, b, "cannot compare non-callable {a} to callable {b}")
        return issubtype_callable(r, a_callable, b_callable)

    if m.is_either(a, m.TypedDictName) and m.is_either(b, m.TypedDictName):
        return issubtype_typed_dict(r, a, b)
    if m.is_either(b, m.TypedDictName):
        return m.NotIsSubType(a, b, "cannot compare non-TypedDict {a} to TypedDict {b}")
    if m.is_either(a, m.TypedDictName):
        if (error := issubtype(r, concrete.as_class(r, a), b)) is not None:
            return m.NotIsSubType(a, b, "{a} is not a subtype of {b}", [error])
        return None

    if isinstance(a, m.Tuple) and isinstance(b, m.Tuple):
        return issubtype_tuple(r, a, b)
    if isinstance(a, m.Tuple):
        return m.NotIsSubType(a, b, "cannot compare tuple {a} to non-tuple {b}")

    if m.is_either(a, m.ClassName) and (m.is_either(b, m.ClassName) or isinstance(b, m.Tuple)):
        return issubtype_class(r, a, b)
    if isinstance(b, m.Tuple):
        return m.NotIsSubType(a, b, "cannot compare non-tuple {a} to tuple {b}")
    if m.is_either(b, m.ClassName):
        return m.NotIsSubType(a, b, "cannot compare non-class {a} to class {b}")

    typing.assert_never(a)
    typing.assert_never(b)


def issubtype_type_var(
    r: m.Registry,
    a: m.TypeVar,
    b: m.MetaType,
) -> m.NotIsSubType | None:
    if a == b:
        return None
    if isinstance(b, m.Union) and _any(a, b, "", (issubtype(r, a, y) for y in b.ts)) is None:
        return None
    bounds = a.bound if isinstance(a.bound, tuple) else (a.bound,)
    return _all(
        a,
        b,
        "type var {a} is not a subtype of {b}",
        (issubtype(r, bound, b) for bound in bounds),
    )


def issubtype_not(
    r: m.Registry,
    a: m.MetaType,
    b: m.Not,
) -> m.NotIsSubType | None:
    if isinstance(a, m.Not):
        return issubtype(r, b.t, a.t)  # contravariant

    if isinstance(b.t, m.Literal):  # a single value, which is either an `a` or it is not
        if issubtype(r, b.t, a) is None:
            return m.NotIsSubType(a, b, "{a} could be what {b} negates")
        return None

    if (literals := concrete.as_literal_union(r, a)) is not None:
        return issubtype(r, literals, b)

    return issubtype(r, b.t, m.Not(a))


def issubtype_literal(
    r: m.Registry,
    a: m.Literal,
    b: m.Literal,
) -> m.NotIsSubType | None:
    if a == b:  # along with its type, as `True == 1`
        return None
    return m.NotIsSubType(a, b, "{a} != {b}")


def issubtype_literal_all(
    r: m.Registry,
    a: m.Literal,
    b: m.MetaType,
) -> m.NotIsSubType | None:
    next_ = issubtype(r, a.t, b)
    if next_ is None:
        return None
    because = [next_]
    return m.NotIsSubType(a, b, "type of {a} is not a subtype of {b}", because)


def issubtype_protocol(
    r: m.Registry,
    a: m.ClassN | m.ProtocolN | m.TypedDictN | m.FnN | m.Tuple | m.Type | m.TypeAny | m.Callable,
    b: m.ProtocolN,
) -> m.NotIsSubType | None:
    because = list[m.NotIsSubType | None]()
    b_class = m.Type.make(b, position=b.position)

    if m.is_either(a, m.ClassName | m.ProtocolName | m.TypedDictName) or isinstance(a, m.Tuple):
        a_ts = concrete.concrete(r, a)
        b_ts = concrete.concrete(r, b, t_self=a)
        a_class = m.Type.make(a, position=a.position)
        because.extend(_issubtype_field(r, a, b, k, a_ts.get(k), y) for k, y in b_ts.items())
        a_class_ts = concrete.concrete(r, a_class)
        b_class_ts = concrete.concrete(r, b_class, t_self=a)
        b_class_ts = {k: b_ for k, b_ in b_class_ts.items() if not b_.unbound}
        because.extend(_issubtype_field(r, a_class, b_class, k, a_class_ts.get(k), y) for k, y in b_class_ts.items())
        return _all(a, b, "{a} does not conform to protocol {b}", because)

    if isinstance(a, m.TypeAny):
        return None  # it could have any attribute

    a_ts = concrete.concrete(r, a, add_dunder_call=True)
    b_ts = concrete.concrete(r, b, t_self=a if isinstance(a, m.Type) else None)
    because.extend(_issubtype_field(r, a, b, k, a_ts.get(k), y) for k, y in b_ts.items())
    # FUTURE: actually check metaclass attributes?
    for k, y in concrete.concrete(r, b_class).items():
        if not y.unbound:
            because.append(m.NotIsSubType(a, b_class, f"the class of {{a}} cannot have attribute {k} in {{b}}"))
    return _all(a, b, "{a} does not conform to protocol {b}", because)


def _issubtype_field(
    r: m.Registry,
    a: m.MetaType,
    b: m.MetaType,
    key: str,
    x: concrete.ConcreteField | None,
    y: concrete.ConcreteField,
) -> m.NotIsSubType | None:
    where = f"attribute {key}"
    if x is None:
        return m.NotIsSubType(a, b, f"{{a}} missing attribute {key} in {{b}}")
    if y.readonly or _is_method(y.t):  # methods and read-only properties are covariant
        return _wrap_result(where, issubtype(r, x.t, y.t))
    if x.readonly or _is_method(x.t):
        return _wrap_result(where, m.NotIsSubType(x.t, y.t, "cannot compare non-settable {a} to settable {b}"))
    if x.t_set is None and y.t_set is None:  # invariant
        return _wrap_result(where, _issame(r, x.t, y.t))
    # a property is covariant in what it returns, and contravariant in what it is set to
    return (
        _wrap_result(where, issubtype(r, x.t, y.t))  #
        or _wrap_result(f"setting attribute {key}", issubtype(r, y.t_set or y.t, x.t_set or x.t))
    )


def _is_method(t: m.MetaType) -> bool:  # as opposed to a `typing.Callable`
    return isinstance(t, m.Callable) and t.name is not None


def issubtype_tuple(r: m.Registry, a: m.Tuple, b: m.Tuple) -> m.NotIsSubType | None:
    pairs = align.align_tuples(r.solver, a, b)
    if isinstance(pairs, m.NotIsSubType):
        return pairs
    return _all(a, b, "{a} is not a subtype of {b}", (issubtype(r, u, v) for u, v in pairs))


def issubtype_typed_dict(r: m.Registry, a: m.TypedDictN, b: m.TypedDictN) -> m.NotIsSubType | None:
    a_dict, b_dict = concrete.concrete_dict(r, a), concrete.concrete_dict(r, b)
    because = list[m.NotIsSubType | None]()
    because.append(_issubtype_item(r, a, b, "every other key", a_dict.extra, b_dict.extra))
    for k in a_dict.fields | b_dict.fields:
        x, y = a_dict.fields.get(k, a_dict.extra), b_dict.fields.get(k, b_dict.extra)
        because.append(_issubtype_item(r, a, b, f"key {k}", x, y))
    return _all(a, b, "{a} is not a subtype of {b}", because)


def _issubtype_item(
    r: m.Registry,
    a: m.TypedDictN,
    b: m.TypedDictN,
    key: str,
    x: m.DictField,
    y: m.DictField,
) -> m.NotIsSubType | None:
    if y.required and not x.required:  # read
        return m.NotIsSubType(a, b, f"{key} is required in {{b}}, but not in {{a}}")
    if y.readonly:  # is covariant
        return _wrap_result(key, issubtype(r, x.t, y.t))
    if x.readonly:  # set
        return m.NotIsSubType(a, b, f"{key} is read-only in {{a}}, but not in {{b}}")
    if x.required and not y.required:  # delete
        return m.NotIsSubType(a, b, f"{key} is required in {{a}}, but not in {{b}}")
    return _wrap_result(key, _issame(r, x.t, y.t))  # invariant


def issubtype_class(
    r: m.Registry,
    a: m.ClassName | m.Specialized[m.ClassName],
    b: m.ClassName | m.Specialized[m.ClassName] | m.Tuple,
) -> m.NotIsSubType | None:
    origin_a = a.t if isinstance(a, m.Specialized) else a
    origin_b = b.t if isinstance(b, m.Specialized) else b
    if origin_a == origin_b:
        if not isinstance(a, m.Specialized) or not isinstance(b, m.Specialized):
            return None  # not generic

        type_vars = r.get(a.t).type_vars
        a_bound = align.align_type_vars(type_vars, a.bound)
        b_bound = align.align_type_vars(type_vars, b.bound)
        because = list[m.NotIsSubType | None]()
        for variance_, u, v in zip(variance.infer_variances(r, a.t), a_bound, b_bound, strict=True):
            if variance_ is m.Variance.INVARIANT:
                because.append(_issame(r, u, v))
            elif variance_ is m.Variance.COVARIANT:
                because.append(issubtype(r, u, v))
            elif variance_ is m.Variance.CONTRAVARIANT:
                because.append(issubtype(r, v, u))
            else:
                typing.assert_never(variance_)
        return _all(a, b, "{a} is not a subtype of {b}", because)

    # Special stdlib case handling
    if origin_a == constants.INT and origin_b in {constants.FLOAT, constants.COMPLEX}:
        return None
    if origin_a == constants.FLOAT and origin_b in {constants.COMPLEX}:
        return None

    bases = specialize.specialize(r, a).bases
    return _any(a, b, "{a} is not a subtype of {b}", (issubtype(r, base, b) for base in bases))


def issubtype_callable(
    r: m.Registry,
    a: m.Callable,
    b: m.Callable,
) -> m.NotIsSubType | None:
    if b.overloads:  # Note: we only explicitly check these with `overloads.check(...)`
        results = (
            _wrap_result(f"overload - {y!r}", issubtype_callable(r, a, y))  #
            for y in b.overloads
        )
        return _all(a, b, "{a} is not a subtype of every overload of {b}", results)
    if a.overloads:
        results = (
            r.solver.rollback_on_not_is_subtype(lambda: _wrap_result(f"overload - {y!r}", issubtype_callable(r, y, b)))
            for y in a.overloads
        )
        return _any(a, b, "no overload of {a} is a subtype of {b}", results)

    if a.type_vars:
        solved = solve.solve(r, a, lambda r, unsolved: issubtype_callable(r, unsolved, b))
        if isinstance(solved, m.NotIsSubType):
            return m.NotIsSubType(a, b, "no specialization of {a} is a subtype of {b}", [solved])
        a = solved

    returns_error = issubtype(r, a.returns, b.returns)  # covariant
    if returns_error is not None:
        return m.NotIsSubType(a, b, "return type mismatch", [returns_error])

    pairs = align.align_params(r.solver, a.parameters, b.parameters)
    if isinstance(pairs, m.NotIsSubType):
        return m.NotIsSubType(a, b, "parameter alignment mismatch between {a} and {b}", [pairs])
    return _all(a, b, "parameter type mismatches", (issubtype(r, u, v) for v, u in pairs))


def issubtype_params(
    r: m.Registry,
    a: m.Params | m.Concatenate,
    b: m.Params | m.Concatenate,
) -> m.NotIsSubType | None:
    pairs = align.align_params(r.solver, b, a)
    if isinstance(pairs, m.NotIsSubType):
        return m.NotIsSubType(a, b, "parameter alignment mismatch between {a} and {b}", [pairs])
    return _all(a, b, "parameter type mismatches", (issubtype(r, v, u) for u, v in pairs))


def get_attr(r: m.Registry, t: m.GetAttr) -> m.MetaType:
    def f(u: m.MetaType) -> m.MetaType:
        return get_attr(r, m.GetAttr(u, t.attr, position=t.position))

    u = t.t
    if isinstance(u, SimpleConversion):
        return f(_simple_conversion(r, u))
    if isinstance(u, m.TypeAlias):
        return f(r.get(u))
    if isinstance(u, m.Type) and isinstance(u.t, m.TypeAlias):
        return f(m.Type.make(r.get(u.t)))
    if isinstance(u, m.Literal):
        return f(u.t)
    if isinstance(u, m.Union):
        ts = [f(v) for v in u.ts]
        if any(isinstance(v, m.Unknown) for v in ts):
            return m.Unknown(position=t.position)  # TODO: how are we going to report these?
        return m.Union.make(*ts, position=t.position)
    if isinstance(u, m.Any | m.TypeAny):
        return m.Any(position=t.position)
    if isinstance(u, m.Unknown | m.Error):
        return u.with_position(t)
    if isinstance(u, m.Not):
        return f(constants.OBJECT)  # all that is known of what is not something is that it is an `object`
    if isinstance(u, m.Intersection):
        raise NotImplementedError()
    if isinstance(u, m.Params | m.Concatenate):
        raise NotImplementedError()  # FUTURE: `P.args` and `P.kwargs`

    if (type_var := u.t if isinstance(u, m.Type) else u) and isinstance(type_var, m.TypeVar) and type_var.as_many:
        read = f(m.Union.make(*(m.swap(u, type_var, v) for v in type_var.as_many)))
        return m.swap(read, type_var.as_many, type_var)

    if (field := concrete.concrete(r, u).get(t.attr)) is None:
        return m.Unknown(position=t.position)
    return field.t.with_position(t)


def _all(
    a: m.MetaType | m.Named,
    b: m.MetaType | m.Named,
    message: str,
    results: typing.Iterable[m.NotIsSubType | None],
) -> m.NotIsSubType | None:
    because = [x for x in results if x is not None]
    if because:
        return m.NotIsSubType(a, b, message, because)
    return None


def _any(
    a: m.MetaType | m.Named,
    b: m.MetaType | m.Named,
    message: str,
    results: typing.Iterable[m.NotIsSubType | None],
) -> m.NotIsSubType | None:
    because = list[m.NotIsSubType]()
    for x in results:
        if x is None:
            return None
        because.append(x)

    return m.NotIsSubType(a, b, message, because)


def _wrap_result(where: str, result: m.NotIsSubType | None) -> m.NotIsSubType | None:
    if result is None:
        return None
    return dataclasses.replace(result, message=f"{where}: {result.message}")


def _issame(r: m.Registry, a: m.MetaType, b: m.MetaType) -> m.NotIsSubType | None:
    if a == b:
        return None
    return _all(a, b, "{a} is not the same type as {b}", (issubtype(r, a, b), issubtype(r, b, a)))


def _simple_conversion(r: m.Registry, a: SimpleConversion) -> m.MetaType:
    if isinstance(a, m.GetAttr):
        return get_attr(r, a)
    if isinstance(a, m.LiteralString):
        return constants.STR
    if isinstance(a, m.NoReturn):
        return constants.NEVER
    if isinstance(a, m.TypeIs):
        return constants.BOOL
    if isinstance(a, m.TypeGuard):
        return constants.BOOL
