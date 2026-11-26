from __future__ import annotations

import contextlib
import contextvars
import dataclasses
import typing

from slypy import check
from slypy import metatypes as m
from slypy import constants


@dataclasses.dataclass(frozen=True, repr=False)
class Unsolved(m.TypeVar):
    """A type var of `a` that is being solved for, which is never equal to the same type var appearing in `b`."""


Bounds = list[tuple[m.MetaType, m.MetaType]]
BOUNDS = contextvars.ContextVar[Bounds | None]("BOUNDS", default=None)


@contextlib.contextmanager
def collecting(bounds: Bounds | None) -> typing.Generator[None]:
    token = BOUNDS.set(bounds)
    try:
        yield
    finally:
        BOUNDS.reset(token)


def solve(
    r: m.Registry,
    a: m.Callable,
    compare: typing.Callable[[m.Callable], m.NotIsSubType | None],
) -> m.Callable | m.NotIsSubType:
    """Specialize `a` by collecting the bounds of its type vars from `compare`, then picking a type within them.

    A bad guess here can only be a false negative, as long as `a` is compared again once it is specialized.
    """

    def unsolve(t: m.MetaType | m.Named) -> m.MetaType | m.Named:
        if isinstance(t, m.TypeVar) and t in a.type_vars:
            # Along with the type vars that its bound and default mention
            return Unsolved(**vars(m.walk(t, lambda u: u if u is t else unsolve(u))))
        return t

    unsolved = m.walk(a, unsolve)
    bounds = Bounds()
    with collecting(bounds):
        error = compare(dataclasses.replace(unsolved, type_vars=()))
    if error is not None:
        return error

    lowers = {type_var: list[m.MetaType]() for type_var in unsolved.type_vars}
    uppers = {type_var: list[m.MetaType]() for type_var in unsolved.type_vars}
    for sub, sup in bounds:
        if sub == sup:  # holds whatever it is solved as
            continue
        if isinstance(sub, Unsolved) and sub in uppers:
            uppers[sub].append(sup)
        elif isinstance(sup, Unsolved) and sup in lowers:
            lowers[sup].append(sub)
        elif (outer := BOUNDS.get()) is not None:
            outer.append((sub, sup))  # is that of a `solve` that this one is inside of

    solutions = dict[m.TypeVar, m.MetaType]()

    def solved(u: m.MetaType | m.Named) -> m.MetaType | m.Named:
        # Any other `Unsolved` is that of a `solve` that this one is inside of
        if isinstance(u, Unsolved) and u in solutions:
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
                r,
                m.walk(type_var, solved),  # its bound and default
                [substitute(t) for t in lowers[type_var]],
                [substitute(t) for t in uppers[type_var]],
            )
            if isinstance(solution, m.NotIsSubType):
                return solution
            solutions[type_var] = solution

    return m.walk(dataclasses.replace(unsolved, type_vars=()), solved)


def _depends_on(type_var: m.TypeVar, bounds: tuple[m.MetaType, ...], pending: set[m.TypeVar]) -> bool:
    others = pending - {type_var}
    return any(mentions(t, others) for t in (type_var, *bounds))  # in its bound or default


def mentions(t: m.MetaType, type_vars: set[m.TypeVar] | None = None) -> bool:
    found = False

    def f(u: m.MetaType | m.Named) -> m.MetaType | m.Named:
        nonlocal found
        found = found or (isinstance(u, Unsolved) if type_vars is None else isinstance(u, m.TypeVar) and u in type_vars)
        return u

    m.walk(t, f)
    return found


def _solve_type_var(
    r: m.Registry,
    type_var: m.TypeVar,
    lowers: list[m.MetaType],
    uppers: list[m.MetaType],
) -> m.MetaType | m.NotIsSubType:
    # Without the lower bounds that are subtypes of other ones, as `list[bool | int]` is not the same as `list[int]`
    distinct = list[m.MetaType]()
    for t in lowers:
        if all(check.issubtype(r, t, u) is not None for u in distinct):
            distinct = [u for u in distinct if check.issubtype(r, u, t) is not None] + [t]
    lower = m.Union.make(*distinct)
    upper = [*uppers]
    default = () if type_var.default is None else (type_var.default,)
    candidates: tuple[m.MetaType, ...]
    if isinstance(type_var.bound, tuple):
        candidates = (*default, *type_var.bound)
    else:
        upper.append(type_var.bound)
        # The smallest type will do, without a lower bound it's the largest type, or else `Never`. Its default comes
        # before its own bound, as that is what it is when nothing else is known of it
        candidates = (lower,) if lowers else (*uppers, *default, type_var.bound, constants.NEVER)

    because = list[m.NotIsSubType | None]()
    for candidate in candidates:
        because = [check.issubtype(r, lower, candidate), *(check.issubtype(r, candidate, t) for t in upper)]
        if all(error is None for error in because):
            return candidate
    return m.NotIsSubType(
        lower,
        type_var,
        "cannot solve type var {b}, which has to be a supertype of {a}",
        [error for error in because if error is not None],
    )
