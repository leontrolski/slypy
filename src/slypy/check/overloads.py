from __future__ import annotations

from dataclasses import replace
import itertools
import typing

from slypy import constants, metatypes as m
from slypy.check import solve, subtype


def check(r: m.Registry, fn: m.Callable) -> m.NotIsSubType | None:
    if not fn.overloads:
        return None

    fn = m.walk_fn(
        fn,
        lambda fn: replace(
            fn,
            parameters=m.swap(fn.parameters, constants.UNKNOWN, constants.OBJECT),
            returns=m.swap(fn.returns, constants.UNKNOWN, constants.ANY),
        ),
    )
    fn_no_overloads = replace(fn, overloads=())
    because = list[m.NotIsSubType]()
    for overload in fn.overloads:
        if (error := _takes(r, fn_no_overloads, overload)) is not None:
            message = f"the implementation does not take all that overload - {overload!r} - does"
            because.append(m.NotIsSubType(fn_no_overloads, overload, message, [error]))
        elif (error := _takes(r, fn_no_overloads, overload, "check_return_both_ways")) is not None:
            message = f"the implementation does not return what overload - {overload!r} - does"
            because.append(m.NotIsSubType(fn_no_overloads, overload, message, [error]))

    for x, y in itertools.combinations(fn.overloads, 2):
        x_with_object = replace(x, parameters=m.swap(x.parameters, constants.ANY, constants.OBJECT))
        y_with_object = replace(y, parameters=m.swap(y.parameters, constants.ANY, constants.OBJECT))
        y_with_never = replace(y, parameters=m.swap(y.parameters, constants.ANY, constants.NEVER))
        if _takes(r, x, y_with_object) is None:
            message = f"overload - {y!r} - is never matched, as overload - {x!r} - takes all that it does"
            because.append(m.NotIsSubType(x, y, message))
        elif _takes(r, y_with_never, x_with_object) is None:
            # FUTURE: when they only take some of the same things, which needs whether two types are disjoint
            if (error := _takes(r, y_with_never, x_with_object, "check_return")) is not None:
                message = (
                    f"overload - {y!r} - takes all that overload - {x!r} - does, without returning all that it does"
                )
                because.append(m.NotIsSubType(x, y, message, [error]))

    if because:
        return m.NotIsSubType(fn, fn, "{a} is not valid", because)
    return None


def _takes(
    r: m.Registry,
    a: m.Callable,
    b: m.Callable,
    return_check: typing.Literal["check_return", "check_return_both_ways"] | None = None,
) -> m.NotIsSubType | None:
    if a.type_vars:
        solved = solve.solve(r, a, lambda r, unsolved: _takes(r, unsolved, b, return_check))
        if isinstance(solved, m.NotIsSubType):
            return solved
        a = solved

    error = subtype.issubtype(r, b.parameters, a.parameters)

    if error is None and return_check == "check_return":
        error = subtype.issubtype(r, b.returns, a.returns)
    if error is None and return_check == "check_return_both_ways":
        if subtype.issubtype(r, a.returns, b.returns) is not None:
            error = r.solver.rollback_on_not_is_subtype(lambda: subtype.issubtype(r, b.returns, a.returns))

    return error
