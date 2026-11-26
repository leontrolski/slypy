from __future__ import annotations

import contextlib
import contextvars
import dataclasses
import typing
from slypy import constants, metatypes as m
from slypy.check import concrete, parameters, solve, specialize, variance


# FUTURE: some caching (readonly registry?) + think about how often to `canonicalize`
def issubtype(r: m.Registry, a: m.MetaType, b: m.MetaType) -> m.NotIsSubType | None:
    with solve.collecting(None):
        return _issubtype(r, a, b)


SimpleConversion = m.GetAttr | m.LiteralString | m.NoReturn | m.TypeIs | m.TypeGuard


def _issubtype(r: m.Registry, a: m.MetaType, b: m.MetaType) -> m.NotIsSubType | None:
    if isinstance(a, SimpleConversion):
        return _issubtype(r, _simple_conversion(r, a), b)
    if isinstance(b, SimpleConversion):
        return _issubtype(r, a, _simple_conversion(r, b))

    if isinstance(a, m.ClassOrProtocolN):
        a = specialize.with_defaults(r, a)
    if isinstance(b, m.ClassOrProtocolN):
        b = specialize.with_defaults(r, b)

    if (bounds := solve.BOUNDS.get()) is not None:
        if isinstance(a, solve.Unsolved) or isinstance(b, solve.Unsolved):
            bounds.append((a, b))
            if isinstance(b, solve.Unsolved) and not isinstance(b.bound, tuple) and solve.mentions(b.bound):
                return _issubtype(r, a, b.bound)
            return None
        if isinstance(b, m.Union) and issubtype(r, a, b) is None:
            return None  # `str` being a subtype of `T | str` says nothing about `T`

    if isinstance(a, m.TypeAlias):
        with _saw(a, b) as seen:
            return None if seen else _issubtype(r, r.get(a), b)
    if isinstance(b, m.TypeAlias):
        with _saw(a, b) as seen:
            return None if seen else _issubtype(r, a, r.get(b))
    if isinstance(a, m.Type) and isinstance(a.t, m.TypeAlias):
        with _saw(a, b) as seen:
            return None if seen else _issubtype(r, m.Type.make(r.get(a.t)), b)
    if isinstance(b, m.Type) and isinstance(b.t, m.TypeAlias):
        with _saw(a, b) as seen:
            return None if seen else _issubtype(r, a, m.Type.make(r.get(b.t)))

    if isinstance(a, m.Any):
        return None
    if isinstance(b, m.Any):
        return None

    if isinstance(a, m.Intersection):
        raise NotImplementedError()
    if isinstance(b, m.Intersection):
        raise NotImplementedError()

    if isinstance(a, m.Unknown):
        return m.NotIsSubType(a, b, "{a} is Unknown")
    if isinstance(b, m.Unknown):
        return m.NotIsSubType(a, b, "{b} is Unknown")

    if isinstance(a, m.Error):
        return m.NotIsSubType(a, b, "{a} is an Error")
    if isinstance(b, m.Error):
        return m.NotIsSubType(a, b, "{b} is an Error")

    if b == constants.OBJECT:
        return None

    if isinstance(a, m.TypeVar):
        return issubtype_type_var(r, a, b)
    if isinstance(a, m.Type) and (narrowed := _narrowed(a.t)):  # it is the same one of them wherever it is
        swaps = [_swap(a.t, v) for v in narrowed]
        return _all(a, b, "{a} is not a subtype of {b}", (_issubtype(r, m.walk(a, f), m.walk(b, f)) for f in swaps))
    if isinstance(a, m.Union):
        return _all(a, b, "union {a} is not a subtype of {b}", (_issubtype(r, x, b) for x in a.ts))
    if isinstance(b, m.TypeVar):
        return m.NotIsSubType(a, b, "{a} is not a subtype of type var {b}, which could be any type within its bound")
    if isinstance(b, m.Union):
        out = _any(a, b, "{a} is not a subtype of union {b}", (_issubtype(r, a, y) for y in b.ts))
        if out is None:
            return None
        if (
            any(isinstance(u, m.Literal) for u in b.ts)
            and (a_ := concrete.as_literal_union(r, a)) is not None
            and _issubtype(r, a_, b) is None
        ):
            return None
        return out

    if isinstance(b, m.Not):
        return issubtype_not(r, a, b)
    if isinstance(a, m.Not):
        return _all(a, b, "{a} is not a subtype of {b}", [_issubtype(r, constants.OBJECT, b)])

    if isinstance(a, m.Literal) and isinstance(b, m.Literal):
        return issubtype_literal(r, a, b)
    if isinstance(a, m.Literal):
        return issubtype_literal_all(r, a, b)
    if isinstance(b, m.Literal):
        if (literal_union := concrete.as_literal_union(r, a)) is not None:
            return _issubtype(r, literal_union, b)
        return m.NotIsSubType(a, b, "cannot compare non-literal {a} to literal {b}")

    if isinstance(b, m.ProtocolN):
        with _saw(a, b) as seen:
            return None if seen else issubtype_protocol(r, a, b)

    if isinstance(a, m.Type) and isinstance(b, m.TypeAny):
        return None
    if isinstance(a, m.TypeAny) and isinstance(b, m.Type | m.TypeAny):
        return None
    if isinstance(a, m.Type) and isinstance(b, m.Type):
        return _issubtype(r, a.t, b.t)
    if isinstance(b, m.Type | m.TypeAny):
        return m.NotIsSubType(a, b, "cannot compare non-type {a} to type {b}")

    if isinstance(b, m.FnName | m.FnSpecialized | m.Callable):
        a_callable, b_callable = concrete.as_callable(r, a), concrete.as_callable(r, b)
        if a_callable is None or b_callable is None:
            return m.NotIsSubType(a, b, "cannot compare non-callable {a} to callable {b}")
        return issubtype_callable(r, a_callable, b_callable)

    if isinstance(a, m.Tuple) and isinstance(b, m.Tuple):
        return issubtype_tuple(r, a, b)
    if isinstance(a, m.Tuple):
        return m.NotIsSubType(a, b, "cannot compare tuple {a} to non-tuple {b}")

    if isinstance(a, m.ClassName | m.ClassSpecialized) and isinstance(b, m.ClassName | m.ClassSpecialized | m.Tuple):
        return issubtype_class(r, a, b)
    if isinstance(b, m.Tuple):
        return m.NotIsSubType(a, b, "cannot compare non-tuple {a} to tuple {b}")
    if isinstance(b, m.ClassName | m.ClassSpecialized):
        return m.NotIsSubType(a, b, "cannot compare non-class {a} to class {b}")

    # FUTURE: handle truthiness like `ty`
    # if isinstance(a, m._AlwaysTruthy | m._AlwaysFalsy) or isinstance(b, m._AlwaysTruthy | m._AlwaysFalsy):
    #     raise NotImplementedError()
    typing.assert_never(a)
    typing.assert_never(b)


def issubtype_type_var(
    r: m.Registry,
    a: m.TypeVar,
    b: m.MetaType,
) -> m.NotIsSubType | None:
    if a == b:
        return None
    if isinstance(b, m.Union) and _any(a, b, "", (_issubtype(r, a, y) for y in b.ts)) is None:
        return None
    bounds = a.bound if isinstance(a.bound, tuple) else (a.bound,)
    return _all(
        a,
        b,
        "type var {a} is not a subtype of {b}",
        (_issubtype(r, bound, b) for bound in bounds),
    )


def issubtype_not(
    r: m.Registry,
    a: m.MetaType,
    b: m.Not,
) -> m.NotIsSubType | None:
    if isinstance(a, m.Not):
        return _issubtype(r, b.t, a.t)  # contravariant

    if isinstance(b.t, m.Literal):  # a single value, which is either an `a` or it is not
        if _issubtype(r, b.t, a) is None:
            return m.NotIsSubType(a, b, "{a} could be what {b} negates")
        return None

    if (literals := concrete.as_literal_union(r, a)) is not None:
        return _issubtype(r, literals, b)

    with _saw(a, b) as seen:
        if seen:
            return m.NotIsSubType(a, b, "{a} could be what {b} negates")
        return _issubtype(r, b.t, m.Not(a))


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
    next_ = _issubtype(r, a.t, b)
    if next_ is None:
        return None
    because = [next_]
    return m.NotIsSubType(a, b, "type of {a} is not a subtype of {b}", because)


def issubtype_protocol(
    r: m.Registry,
    a: m.ClassOrProtocolN | m.Tuple | m.Type | m.TypeAny | m.FnName | m.FnSpecialized | m.Callable,
    b: m.ProtocolN,
) -> m.NotIsSubType | None:
    b_class = m.Type.make(b, position=b.position)

    if isinstance(a, m.ClassOrProtocolN | m.Tuple):
        a_ts = concrete.concrete(r, a).attributes
        b_ts = concrete.concrete(r, b, t_self=a).attributes
        a_class = m.Type.make(a, position=a.position)
        because = _issubtype_fields(r, a, b, a_ts, b_ts)
        a_class_ts = concrete.concrete(r, a_class).attributes
        b_class_ts = concrete.concrete(r, b_class, t_self=a).attributes
        b_class_ts = {k: b_ for k, b_ in b_class_ts.items() if not b_.unbound}
        because += _issubtype_fields(r, a_class, b_class, a_class_ts, b_class_ts)
        return _all(a, b, "{a} does not conform to protocol {b}", because)

    if isinstance(a, m.TypeAny):
        return None  # it could have any attribute

    a_ts = concrete.concrete(r, a).attributes
    if isinstance(a, m.Type) and (a_callable := concrete.as_callable(r, a)) is not None:
        a_ts["__call__"] = concrete.ConcreteField(a_callable, readonly=True)  # its `__init__`

    b_ts = concrete.concrete(r, b, t_self=a if isinstance(a, m.Type) else None).attributes
    because = _issubtype_fields(r, a, b, a_ts, b_ts)
    # FUTURE: actually check metaclass attributes?
    for k, b_ in concrete.concrete(r, b_class).attributes.items():
        if not b_.unbound:
            because.append(m.NotIsSubType(a, b_class, f"the class of {{a}} cannot have attribute {k} in {{b}}"))
    return _all(a, b, "{a} does not conform to protocol {b}", because)


def _issubtype_fields(
    r: m.Registry,
    a: m.MetaType,
    b: m.MetaType,
    a_ts: dict[str, concrete.ConcreteField],
    b_ts: dict[str, concrete.ConcreteField],
) -> list[m.NotIsSubType | None]:
    because = list[m.NotIsSubType | None]()

    for k, b_ in b_ts.items():
        a_ = a_ts.get(k)
        if a_ is None:
            because.append(m.NotIsSubType(a, b, f"{{a}} missing attribute {k} in {{b}}"))
        elif b_.readonly or _is_method(b_.t):  # methods and read-only properties are covariant
            because.append(_issubtype(r, a_.t, b_.t))
        elif a_.readonly or _is_method(a_.t):
            because.append(m.NotIsSubType(a_.t, b_.t, "cannot compare non-settable {a} to settable {b}"))
        elif a_.t_set is None and b_.t_set is None:  # invariant
            because.append(_issame(r, a_.t, b_.t))
        else:  # a property is covariant in what it returns, and contravariant in what it is set to
            because.append(_issubtype(r, a_.t, b_.t))
            because.append(_issubtype(r, b_.t_set or b_.t, a_.t_set or a_.t))

    return because


def _is_method(t: m.MetaType) -> bool:  # as opposed to a `typing.Callable`
    return isinstance(t, m.Callable) and t.name is not None


def issubtype_tuple(
    r: m.Registry,
    a: m.Tuple,
    b: m.Tuple,
) -> m.NotIsSubType | None:
    pairs: typing.Iterable[tuple[m.MetaType, m.MetaType]]
    if not isinstance(b.ts, tuple):  # a tuple of any length is the union of the tuples of every length
        pairs = ((u, b.ts) for u in (a.ts if isinstance(a.ts, tuple) else (a.ts,)))
    elif not isinstance(a.ts, tuple):
        if not isinstance(a.ts, m.Any):  # `tuple[Any, ...]` is the gradual tuple, compatible with every tuple
            return m.NotIsSubType(a, b, "cannot compare non-static-tuple {a} to static-tuple {b}")
        pairs = ((a.ts, v) for v in b.ts)
    elif len(a.ts) != len(b.ts):
        return m.NotIsSubType(a, b, "{a} is not the same length as {b}")
    else:
        pairs = zip(a.ts, b.ts, strict=True)

    return _all(a, b, "{a} is not a subtype of {b}", (_issubtype(r, u, v) for u, v in pairs))


def issubtype_class(
    r: m.Registry,
    a: m.ClassName | m.ClassSpecialized,
    b: m.ClassName | m.ClassSpecialized | m.Tuple,
) -> m.NotIsSubType | None:
    origin_a = a.t if isinstance(a, m.ClassSpecialized) else a
    origin_b = b.t if isinstance(b, m.ClassSpecialized) else b
    if origin_a == origin_b:
        if not isinstance(a, m.ClassSpecialized) or not isinstance(b, m.ClassSpecialized):
            return None  # not generic

        variances = variance.infer_variances(r, a.t)
        if len(variances) != len(a.bound):
            return m.NotIsSubTypeError(a, b, "{a} has wrong number of args")
        if len(variances) != len(b.bound):
            return m.NotIsSubTypeError(a, b, "{b} has wrong number of args")

        because = list[m.NotIsSubType | None]()
        for variance_, u, v in zip(variances, a.bound, b.bound, strict=True):
            if variance_ is m.Variance.INVARIANT:
                because.append(_issame(r, u, v))
            elif variance_ is m.Variance.COVARIANT:
                because.append(_issubtype(r, u, v))
            elif variance_ is m.Variance.CONTRAVARIANT:
                because.append(_issubtype(r, v, u))
            else:
                typing.assert_never(variance_)
        return _all(a, b, "{a} is not a subtype of {b}", because)

    # Special stdlib case handling
    if origin_a == constants.INT and origin_b in {constants.FLOAT, constants.COMPLEX}:
        return None
    if origin_a == constants.FLOAT and origin_b in {constants.COMPLEX}:
        return None

    if isinstance(a, m.ClassName):
        bases = r.get(a).bases
    else:
        bases = specialize.specialize(r, a).bases

    return _any(a, b, "{a} is not a subtype of {b}", (_issubtype(r, base, b) for base in bases))


def issubtype_callable(
    r: m.Registry,
    a: m.Callable,
    b: m.Callable,
) -> m.NotIsSubType | None:
    if a.type_vars:
        solved = solve.solve(r, a, lambda unsolved: issubtype_callable(r, unsolved, b))
        if isinstance(solved, m.NotIsSubType):
            return m.NotIsSubType(a, b, "no specialization of {a} is a subtype of {b}", [solved])
        a = solved

    returns_error = _issubtype(r, a.returns, b.returns)  # covariant
    if returns_error is not None:
        return m.NotIsSubType(a, b, "return type mismatch", [returns_error])

    aligned = parameters.align_parameters(a, b)
    if isinstance(aligned, m.NotIsSubType):
        return m.NotIsSubType(a, b, "parameter alignment mismatch between {a} and {b}", [aligned])

    return _all(
        a,
        b,
        "parameter type mismatches",
        (_issubtype(r, p_b.t, p_a.t) for p_a, p_b in aligned),  # contravariant
    )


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

    type_var = u.t if isinstance(u, m.Type) else u
    if narrowed := _narrowed(type_var):  # is read from each one of them, where `Self` is still the type var
        read = f(m.Union.make(*(m.walk(u, _swap(type_var, v)) for v in narrowed)))
        return m.walk(read, lambda v: type_var if v in narrowed else v)

    if (field := concrete.concrete(r, u).attributes.get(t.attr)) is None:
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
    results = _alternatives(results)  # deliberately doesn't short-circuit
    because = [x for x in results if x is not None]
    if len(because) == len(results):
        return m.NotIsSubType(a, b, message, because)
    return None


def _alternatives(results: typing.Iterable[m.NotIsSubType | None]) -> list[m.NotIsSubType | None]:
    if (bounds := solve.BOUNDS.get()) is None:
        return list(results)

    # Drop the bounds of the alternatives that fail.
    out = list[m.NotIsSubType | None]()
    start = len(bounds)
    for result in results:
        if result is not None:
            del bounds[start:]
        start = len(bounds)
        out.append(result)
    return out


def _issame(r: m.Registry, a: m.MetaType, b: m.MetaType) -> m.NotIsSubType | None:
    if a == b:
        return None
    return _all(a, b, "{a} is not the same type as {b}", (_issubtype(r, a, b), _issubtype(r, b, a)))


# A type var with constraints is whichever one of them, which is what it is when it is bound by each one.
# `concrete` is of one class, so `_issubtype` and `get_attr` get to each one before it
def _narrowed(t: m.MetaType) -> list[m.TypeVar]:
    if isinstance(t, m.TypeVar) and isinstance(t.bound, tuple):
        return [dataclasses.replace(t, bound=constraint) for constraint in t.bound]
    return []


def _swap(old: m.MetaType, new: m.MetaType) -> typing.Callable[[m.MetaType | m.Named], m.MetaType | m.Named]:
    return lambda u: new if u == old else u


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


_seen = contextvars.ContextVar[frozenset[tuple[m.MetaType, m.MetaType]]]("_seen", default=frozenset())


@contextlib.contextmanager
def _saw(a: m.MetaType, b: m.MetaType) -> typing.Generator[bool]:
    equal_or_seen = a == b or (a, b) in _seen.get()
    token = _seen.set(_seen.get() | {(a, b)})
    try:
        yield equal_or_seen
    finally:
        _seen.reset(token)
