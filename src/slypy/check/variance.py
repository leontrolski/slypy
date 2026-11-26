from __future__ import annotations

import dataclasses
import typing
from slypy import metatypes as m
from slypy.check import specialize
from functools import partial

PassThrough = (
    m.Literal
    | m.TypeVar
    | m.Unknown
    | m.Any
    | m.TypeAny
    | m.Error
    | m.LiteralString
    | m.NoReturn
    | m.TypeIs
    | m.TypeGuard
)


def infer_variances(
    r: m.Registry,
    name: m.ClassName | m.ProtocolName | m.FnName,
    seen: frozenset[m.Name | m.TypeAlias] = frozenset(),
) -> tuple[m.VarianceInferred, ...]:
    return tuple(
        _single(_walk(r, type_var, name, m.Variance.COVARIANT, seen))
        if type_var.variance is m.Variance.INFER_VARIANCE
        else type_var.variance
        for type_var in r.get(name).type_vars
    )


def _mul(a: m.VarianceInferred, b: m.VarianceInferred) -> m.VarianceInferred:
    if a is m.Variance.INVARIANT or b is m.Variance.INVARIANT:
        return m.Variance.INVARIANT
    if a is b:
        return m.Variance.COVARIANT
    return m.Variance.CONTRAVARIANT


def _walk(
    r: m.Registry,
    type_var: m.TypeVar,
    t: m.MetaType | m.Named,
    cur: m.VarianceInferred,
    seen: frozenset[m.Name | m.TypeAlias],
) -> set[m.VarianceInferred]:
    if t == type_var:
        return {cur}

    f = partial(_walk, r, type_var)

    if isinstance(t, m.GetAttr):
        raise NotImplementedError()

    if isinstance(t, m.Name | m.TypeAlias):
        if t in seen:
            return set()
        seen |= {t}
        resolved = r.get(t)
        return f(resolved, cur, seen)

    variances: set[m.VarianceInferred] = set()
    if isinstance(t, PassThrough):
        return set()
    if isinstance(t, m.Type):
        return f(t.t, cur, seen)
    if isinstance(t, m.Not):
        return f(t.t, _mul(cur, m.Variance.CONTRAVARIANT), seen)
    if isinstance(t, m.Union | m.Tuple | m.Intersection):
        ts = t.ts if isinstance(t.ts, tuple | frozenset | list) else (t.ts,)
        for child in ts:
            variances |= f(child, cur, seen)
        return variances
    if isinstance(t, m.Callable):
        if not isinstance(t.parameters, m.AnyParameters):
            for param in t.parameters:
                variances |= f(param.t, _mul(cur, m.Variance.CONTRAVARIANT), seen)
        return variances | f(t.returns, _mul(cur, m.Variance.COVARIANT), seen)
    if isinstance(t, m.ClassSpecialized | m.ProtocolSpecialized):
        t = specialize.with_defaults(r, t)
    if isinstance(t, m.ClassSpecialized | m.ProtocolSpecialized | m.FnSpecialized):
        for arg, variance in zip(t.bound, infer_variances(r, t.t, seen), strict=True):
            variances |= f(arg, _mul(cur, variance), seen)
        return variances
    if isinstance(t, m.Class | m.Protocol):
        for base in t.bases:
            if isinstance(base, m.ClassSpecialized | m.ProtocolSpecialized | m.Tuple):
                variances |= f(base, cur, seen)
        for field in t.fields:
            if isinstance(field.t, m.Method):
                if field.t.kind == "staticmethod":
                    continue
                if field.name in ("__init__", "__new__"):
                    continue
                fn = r.get(field.t.fn)
                if not isinstance(fn.parameters, m.AnyParameters):
                    fn = dataclasses.replace(fn, parameters=fn.parameters[1:])  # without `self`
                variances |= f(fn, cur, seen)
                if field.t_set is not None:  # a property is contravariant in what it is set to
                    variances |= f(field.t_set, _mul(cur, m.Variance.CONTRAVARIANT), seen)
            elif field.readonly:
                variances |= f(field.t, _mul(cur, m.Variance.COVARIANT), seen)
            elif field.t_set is not None:
                variances |= f(field.t, _mul(cur, m.Variance.COVARIANT), seen)
                variances |= f(field.t_set, _mul(cur, m.Variance.CONTRAVARIANT), seen)
            else:  # Mutable attribute
                variances |= f(field.t, _mul(cur, m.Variance.INVARIANT), seen)
        return variances

    return typing.assert_never(t)


def _single(variances: set[m.VarianceInferred]) -> m.VarianceInferred:
    if m.Variance.INVARIANT in variances or (
        m.Variance.COVARIANT in variances and m.Variance.CONTRAVARIANT in variances
    ):
        return m.Variance.INVARIANT
    elif m.Variance.CONTRAVARIANT in variances:
        return m.Variance.CONTRAVARIANT
    elif m.Variance.COVARIANT in variances:
        return m.Variance.COVARIANT
    # Unused TypeVar defaults to COVARIANT per PEP 695
    return m.Variance.COVARIANT
