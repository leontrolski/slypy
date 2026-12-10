from __future__ import annotations

import dataclasses
import typing

from slypy.check import subtype
from slypy import metatypes as m
from slypy import constants


@dataclasses.dataclass(frozen=True, repr=False)
class Unsolved(m.TypeVar):
    """A type var of `a` that is being solved for, which is never equal to the same type var appearing in `b`."""


@dataclasses.dataclass(frozen=True, repr=False)
class UnsolvedTuple(m.TypeVarTuple):
    """Like `Unsolved`, its bounds are those of the `tuple[*Ts]` that it is unpacked in."""


@dataclasses.dataclass(frozen=True, repr=False)
class UnsolvedParams(m.ParamSpec):
    """Like `Unsolved`, its bounds are those of the `m.Concatenate` that is only it."""


class BoundsSolver(m.Solver):
    bounds: list[tuple[m.MetaType, m.MetaType]]

    def __init__(self) -> None:
        super().__init__()
        self.bounds = []

    def add(self, a: m.MetaType, b: m.MetaType) -> None:
        self.bounds.append((a, b))

    def rollback_on_not_is_subtype(self, f: typing.Callable[[], m.NotIsSubType | None]) -> m.NotIsSubType | None:
        snapshot = len(self.bounds)
        out = f()
        if out is not None:
            del self.bounds[snapshot:]
        return out

    def return_early(self, r: m.Registry, a: m.MetaType, b: m.MetaType) -> m.Early | None:
        if isinstance(a, Unsolved) or isinstance(b, Unsolved):
            self.add(a, b)
            if isinstance(b, Unsolved) and not isinstance(b.bound, tuple) and mentions(b.bound):
                return m.Early(subtype.issubtype(r, a, b.bound))
            return m.Early(None)
        if isinstance(b, m.Union) and subtype.issubtype(r.original(), a, b) is None:
            return m.Early(None)  # `str` being a subtype of `T | str` says nothing about `T`
        return None


def solve(
    r: m.Registry,
    a: m.Callable,
    compare: typing.Callable[[m.Registry[BoundsSolver], m.Callable], m.NotIsSubType | None],
) -> m.Callable | m.NotIsSubType:
    """Specialize `a` by collecting the bounds of its type vars from `compare`, then picking a type within them.

    A bad guess here can only be a false negative, as long as `a` is compared again once it is specialized.
    """
    r_solve = r.with_solver(BoundsSolver())

    def unsolve(
        t: m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec,
    ) -> m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec:
        if isinstance(t, m.TypeVar | m.TypeVarTuple | m.ParamSpec) and t in a.type_vars:
            # Along with the type vars that its bound and default mention
            unsolved: type[Unsolved | UnsolvedTuple | UnsolvedParams] = UnsolvedParams
            if not isinstance(t, m.ParamSpec):
                unsolved = Unsolved if isinstance(t, m.TypeVar) else UnsolvedTuple
            return unsolved(**vars(m.walk(t, lambda u: u if u is t else unsolve(u))))
        return t

    unsolved = m.walk(a, unsolve)
    error = compare(r_solve, dataclasses.replace(unsolved, type_vars=()))
    if error is not None:
        return error

    lowers = {type_var: list[m.MetaType]() for type_var in unsolved.type_vars}
    uppers = {type_var: list[m.MetaType]() for type_var in unsolved.type_vars}
    for sub, sup in r_solve.solver.bounds:
        if sub == sup:  # holds whatever it is solved as
            continue
        if (type_var := _bounded(sub)) in uppers:
            uppers[type_var].append(sup)
        elif (type_var := _bounded(sup)) in lowers:
            lowers[type_var].append(sub)
        else:
            r.solver.add(sub, sup)  # is that of a `solve` that this one is inside of

    solutions = dict[m.TypeVar | m.TypeVarTuple | m.ParamSpec, m.MetaType]()

    def solved(
        u: m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec,
    ) -> m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec:
        # Any other `Unsolved` is that of a `solve` that this one is inside of
        if isinstance(u, Unsolved | UnsolvedTuple | UnsolvedParams) and u in solutions:
            return solutions[u].with_position(u)
        if isinstance(u, m.Type) and isinstance(u.t, Unsolved) and isinstance(solutions.get(u.t), m.Any):
            return m.TypeAny(position=u.position)
        return u

    def substitute(t: m.MetaType) -> m.MetaType:
        return m.walk(t, solved)

    # A type var bounded by another one (Self, or `def f[T: U]`) is solved after that one.
    remaining = list(unsolved.type_vars)
    while remaining:
        pending = set(remaining)
        ready = [
            type_var
            for type_var in remaining
            if not _depends_on(type_var, (*lowers[type_var], *uppers[type_var]), pending)
        ]
        if not ready:
            ready = remaining
        remaining = [type_var for type_var in remaining if type_var not in ready]

        for type_var in ready:
            solution = _solve_type_var(
                r_solve,
                m.walk(type_var, solved),  # its bound and default
                [substitute(t) for t in lowers[type_var]],
                [substitute(t) for t in uppers[type_var]],
            )
            if isinstance(solution, m.NotIsSubType):
                return solution
            solutions[type_var] = solution

    return m.walk(dataclasses.replace(unsolved, type_vars=()), solved)


def _bounded(t: m.MetaType) -> m.TypeVar | m.TypeVarTuple | m.ParamSpec | None:
    """The type var that `t` is a bound of.

    An `UnsolvedTuple` is unpacked in a tuple, and an `UnsolvedParams` is all of the parameters.
    """
    if isinstance(t, m.Tuple) and isinstance(t.many, UnsolvedTuple) and not t.prefix and not t.suffix:
        return t.many
    if isinstance(t, m.Concatenate) and isinstance(t.spec, UnsolvedParams) and not t.positional:
        return t.spec
    return t if isinstance(t, Unsolved) else None


def _depends_on(
    type_var: m.TypeVar | m.TypeVarTuple | m.ParamSpec,
    bounds: tuple[m.MetaType, ...],
    pending: set[m.TypeVar | m.TypeVarTuple | m.ParamSpec],
) -> bool:
    others = pending - {type_var}
    return any(mentions(t, others) for t in (type_var, *bounds))  # in its bound or default


def mentions(
    t: m.MetaType | m.TypeVarTuple | m.ParamSpec,
    type_vars: set[m.TypeVar | m.TypeVarTuple | m.ParamSpec] | None = None,
) -> bool:
    found = False

    def f(
        u: m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec,
    ) -> m.MetaType | m.Named | m.TypeVarTuple | m.ParamSpec:
        nonlocal found
        if type_vars is None:
            found = found or isinstance(u, Unsolved | UnsolvedTuple | UnsolvedParams)
        else:
            found = found or (isinstance(u, m.TypeVar | m.TypeVarTuple | m.ParamSpec) and u in type_vars)
        return u

    m.walk(t, f)
    return found


def _solve_type_var(
    r: m.Registry,
    type_var: m.TypeVar | m.TypeVarTuple | m.ParamSpec,
    lowers: list[m.MetaType],
    uppers: list[m.MetaType],
) -> m.MetaType | m.NotIsSubType:
    # Without the lower bounds that are subtypes of other ones, as `list[bool | int]` is not the same as `list[int]`
    distinct = list[m.MetaType]()
    for t in lowers:
        if all(subtype.issubtype(r, t, u) is not None for u in distinct):
            distinct = [u for u in distinct if subtype.issubtype(r, u, t) is not None] + [t]
    lower = m.Union.make(*distinct)
    upper = [*uppers]
    default = () if type_var.default is None else (type_var.default,)
    candidates: tuple[m.MetaType, ...]
    if isinstance(type_var, m.TypeVarTuple):
        # Has to be one `Tuple`, which neither a union of its lower bounds nor `Never` is
        candidates = (*uppers, *default, m.Tuple.make((), constants.OBJECT))
        if lowers:
            candidates = (lower,) if isinstance(lower, m.Tuple) else ()
    elif isinstance(type_var, m.ParamSpec):
        # Has to be parameters, the same as a `TypeVarTuple` has to be one `Tuple`
        candidates = (*uppers, *default, m.Params(args=m.Tuple.make((), constants.OBJECT), kwargs=constants.OBJECT))
        if lowers:
            candidates = (lower,) if isinstance(lower, m.Params | m.Concatenate) else ()
    elif isinstance(type_var.bound, tuple):
        candidates = (*default, *type_var.bound)
    else:
        upper.append(type_var.bound)
        # The smallest type will do, without a lower bound it's the largest type, or else `Never`. Its default comes
        # before its own bound, as that is what it is when nothing else is known of it
        candidates = (lower,) if lowers else (*uppers, *default, type_var.bound, constants.NEVER)

    because = list[m.NotIsSubType | None]()
    for candidate in candidates:
        because = [subtype.issubtype(r, lower, candidate), *(subtype.issubtype(r, candidate, t) for t in upper)]
        if all(error is None for error in because):
            return candidate
    unsolved: m.MetaType
    if isinstance(type_var, m.TypeVarTuple):
        unsolved = m.Tuple.make((), type_var)
    elif isinstance(type_var, m.ParamSpec):
        unsolved = m.Concatenate(spec=type_var)
    else:
        unsolved = type_var
    return m.NotIsSubType(
        lower,
        unsolved,
        "cannot solve type var {b}, which has to be a supertype of {a}",
        [error for error in because if error is not None],
    )
