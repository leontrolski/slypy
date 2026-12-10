from __future__ import annotations

import dataclasses
import typing
from slypy import metatypes as m
from slypy.check import align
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
    name: m.ClassName | m.ProtocolName | m.TypedDictName | m.FnName,
    seen: frozenset[m.Name | m.TypeAlias] = frozenset(),
) -> tuple[m.VarianceInferred, ...]:
    variances = list[m.VarianceInferred]()
    for type_var in r.get(name).type_vars:
        if isinstance(type_var, m.TypeVarTuple | m.ParamSpec):
            variances.append(m.Variance.INVARIANT)  # always
        elif type_var.variance is m.Variance.INFER_VARIANCE:
            variances.append(_single(_walk(r, type_var, name, m.Variance.COVARIANT, seen)))
        else:
            variances.append(type_var.variance)
    return tuple(variances)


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
    if isinstance(t, m.Tuple):
        for child in t.ts:
            variances |= f(child, cur, seen)
        return variances
    if isinstance(t, m.Union | m.Intersection):
        for child in t.ts:
            variances |= f(child, cur, seen)
        return variances
    if isinstance(t, m.Params):
        for child in (p.t for p in (*t.positional, *t.either, *t.keyword)):
            variances |= f(child, cur, seen)
        for child in t.args.ts:
            variances |= f(child, cur, seen)
        if t.kwargs is not None:
            variances |= f(t.kwargs, cur, seen)
        return variances
    if isinstance(t, m.Concatenate):
        for child in (p.t for p in t.positional):
            variances |= f(child, cur, seen)
        return variances
    if isinstance(t, m.Callable):
        for signature in t.overloads or (t,):
            variances |= f(signature.parameters, _mul(cur, m.Variance.CONTRAVARIANT), seen)
            variances |= f(signature.returns, _mul(cur, m.Variance.COVARIANT), seen)
        return variances
    if isinstance(t, m.Specialized):
        args = align.align_type_vars(r.get(t.t).type_vars, t.bound)
        for arg, variance in zip(args, infer_variances(r, t.t, seen), strict=True):
            variances |= f(arg, _mul(cur, variance), seen)
        # else just ignore - we'll catch this elsewhere
        return variances
    if isinstance(t, m.Class | m.Protocol):
        for base in t.bases:
            if isinstance(base, m.Specialized | m.Tuple):
                variances |= f(base, cur, seen)
        for field in t.fields:
            if isinstance(field.t, m.Method):
                if field.t.kind == "staticmethod":
                    continue
                if field.name in ("__init__", "__new__"):
                    continue
                fn_ = r.get(field.t.fn)
                for fn in fn_.overloads or (fn_,):
                    _, rest = align.first_rest(fn.parameters)  # without `self`
                    variances |= f(dataclasses.replace(fn, parameters=rest), cur, seen)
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
    if isinstance(t, m.TypedDict):
        for base_ in t.bases:
            if isinstance(base_, m.Specialized):
                variances |= f(base_, cur, seen)
        for item in t.fields if t.extra_items is None else (*t.fields, t.extra_items):
            variance = m.Variance.COVARIANT if item.readonly else m.Variance.INVARIANT
            variances |= f(item.t, _mul(cur, variance), seen)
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
