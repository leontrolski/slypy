from __future__ import annotations

import dataclasses
import itertools

from slypy import constants, metatypes as m
from slypy.check import solve


def align_params(
    solver: m.Solver,
    a: m.Params | m.Concatenate,
    b: m.Params | m.Concatenate,
) -> list[tuple[m.MetaType, m.MetaType]] | m.NotIsSubType:
    if isinstance(a, m.Concatenate) or (isinstance(b, m.Concatenate) and isinstance(b.spec, solve.UnsolvedParams)):
        return _align_concatenate(solver, a, b)
    if isinstance(b, m.Concatenate):
        b = m.Params(positional=b.positional, args=m.Tuple.make((), constants.OBJECT), kwargs=constants.OBJECT)

    a_named, b_named = params_named(a), params_named(b)
    a_pos, b_pos = a_named.positionals, b_named.positionals
    a_kw, b_kw = a_named.keywords, b_named.keywords
    a_after, b_after = a_named.after_positionals, b_named.after_positionals
    a_each, b_each, b_kwargs = a_after.each, b_after.each, b.kwargs
    a_var, b_var = a_after.many is not None, b_after.many is not None

    # `*args: *Ts` is not the type of each of the `args`, and it is not any number of them: all that it takes is
    # compared at once below, as a tuple, with all that the other one takes in its place
    is_b_unpacked = b_var and b_each is None
    is_unpacked = is_b_unpacked or (a_var and a_each is None)

    is_any = isinstance(b.args.each, m.Any) and isinstance(b.kwargs, m.Any)
    if is_any:
        b_each, b_kwargs, b_var = None, None, False

    # `a` must accept every positional argument a caller of `b` might pass.
    if b_each is not None and not a_var:
        return m.NotIsSubType(a, b, "{a} does not accept *args")
    if not a_var and len(a_pos) < len(b_pos):
        return m.NotIsSubType(a, b, "{a} accepts too few positional parameters")

    b_min_pos = sum(1 for p in b_pos if p not in b.either and not p.has_default)
    b_req_kw_names = {p.name for p in b.keyword if not p.has_default}
    b_pos_indices = {p.name: i for i, p in enumerate(b_pos) if p.name is not None}

    for i, a_param in enumerate(a_pos):
        if a_param.has_default or ((is_b_unpacked or is_any) and i >= len(b_pos)):
            continue
        if a_param not in a.either:
            if b_min_pos <= i:
                return m.NotIsSubType(a, b, "{a} requires more positional parameters than {b} provides")
        elif a_param.name is not None and a_param.name not in b_req_kw_names:
            b_param = b_kw.get(a_param.name)
            is_req_either = b_param is not None and b_param in b.either and not b_param.has_default
            if (b_pos_indices[a_param.name] < i) if is_req_either else (b_min_pos <= i):
                return m.NotIsSubType(a, b, f"{{b}} does not always provide parameter {a_param.name}")

    for a_param in a.keyword:
        if a_param.has_default or a_param.name in b_req_kw_names or (is_any and a_param.name not in b_kw):
            continue
        return m.NotIsSubType(a, b, f"{{b}} does not always provide keyword {a_param.name}")

    for i, a_param in enumerate(a_pos if b_var else a_pos[: len(b_pos)]):
        if a_param not in a.either or a_param.name is None:
            continue
        b_param = b_kw.get(a_param.name)  # what takes this name as a keyword in `b`, or else its `**kwargs`
        if (b_kwargs is not None) if b_param is None else (b_param in b.keyword or i < b_pos_indices[a_param.name]):
            return m.NotIsSubType(a, b, f"{{b}} can provide parameter {a_param.name} twice")

    pairs: list[tuple[m.MetaType, m.MetaType]] = []
    limit = max(len(b_pos), len(a_pos)) if b_var else len(b_pos)
    if is_unpacked:
        limit = min(len(a_pos), len(b_pos))

    for a_param_, b_param_ in itertools.zip_longest(a_pos[:limit], b_pos[:limit], fillvalue=None):
        a_t = a_each if a_param_ is None else a_param_.t
        b_t = b_each if b_param_ is None else b_param_.t
        if a_t is None or b_t is None:
            return m.NotIsSubType(a, b, "{a} accepts too few positional parameters")
        is_either = a_param_ in a.either and b_param_ in b.either
        if is_either and a_param_ is not None and b_param_ is not None and a_param_.name != b_param_.name:
            return m.NotIsSubType(a, b, "{a} and {b} use different positional parameter names")
        pairs.append((a_t, b_t))

    if a_each is not None and b_each is not None:
        pairs.append((a_each, b_each))

    for name, b_param in b_kw.items():
        a_t = a_kw[name].t if name in a_kw else a.kwargs
        if a_t is None:
            return m.NotIsSubType(a, b, f"{{a}} missing keyword parameter {name}")
        pairs.append((a_t, b_param.t))

    if b_kwargs is not None:
        if a.kwargs is None:
            return m.NotIsSubType(a, b, "{a} does not accept **kwargs")
        pairs.append((a.kwargs, b_kwargs))
        pairs.extend((a_param.t, b_kwargs) for name, a_param in a_kw.items() if name not in b_kw)

    if is_unpacked:
        a_left = a_pos[limit:] if b_after.many is not None else ()  # without those that `b` never passes
        pairs.append((_left(a_left, a_after), _left(b_pos[limit:], b_after)))
    return pairs


def _left(pos: tuple[m.Param, ...], rest: m.Tuple) -> m.Tuple:
    return m.Tuple.make(tuple(p.t for p in pos)).concat(rest)


def _align_concatenate(
    solver: m.Solver,
    a: m.Params | m.Concatenate,
    b: m.Params | m.Concatenate,
) -> list[tuple[m.MetaType, m.MetaType]] | m.NotIsSubType:
    count = min(len(params.positional) for params in (a, b) if isinstance(params, m.Concatenate))
    a_named, b_named = params_named(a), params_named(b)
    a_pos, b_pos = a_named.positionals, b_named.positionals
    pairs: list[tuple[m.MetaType, m.MetaType]] = []
    for i in range(count):
        if i < len(a_pos):
            a_t = a_pos[i].t
        elif a_named.after_positionals.each is not None:
            a_t = a_named.after_positionals.each  # `*args: int` takes any number more of them
        else:
            return m.NotIsSubType(a, b, "{a} accepts too few positional parameters")
        if i < len(b_pos):
            # Which a caller of `b` can leave out, or pass by name
            if b_pos[i].has_default or (isinstance(b, m.Params) and b_pos[i] in b.either):
                return m.NotIsSubType(a, b, f"{{b}} does not always provide positional parameter {i}")
            pairs.append((a_t, b_pos[i].t))
        elif isinstance(b, m.Concatenate) or not (isinstance(b.args.each, m.Any) and isinstance(b.kwargs, m.Any)):
            return m.NotIsSubType(a, b, "{a} requires more positional parameters than {b} provides")

    a_left, b_left = _after(a, count), _after(b, count)
    if a_left == b_left:
        return pairs
    if _is_unsolved(a_left) or _is_unsolved(b_left):
        solver.add(b_left, a_left)
        return pairs
    if b_left == constants.ANY_PARAMS:
        return pairs
    return m.NotIsSubType(a_left, b_left, "{a} could be any parameters, which are not always {b}")


def _after(params: m.Params | m.Concatenate, count: int) -> m.Params | m.Concatenate:
    if isinstance(params, m.Concatenate):
        return dataclasses.replace(params, positional=params.positional[count:])
    either = max(count - len(params.positional), 0)
    prefix = max(either - len(params.either), 0)
    return dataclasses.replace(
        params,
        positional=params.positional[count:],
        either=params.either[either:],
        args=dataclasses.replace(params.args, prefix=params.args.prefix[prefix:]),
    )


def _is_unsolved(params: m.Params | m.Concatenate) -> bool:
    return isinstance(params, m.Concatenate) and isinstance(params.spec, solve.UnsolvedParams) and not params.positional


def align_tuples(solver: m.Solver, a: m.Tuple, b: m.Tuple) -> list[tuple[m.MetaType, m.MetaType]] | m.NotIsSubType:
    a_prefix, a_many, a_suffix = a.prefix, a.many, a.suffix
    b_prefix, b_many, b_suffix = b.prefix, b.many, b.suffix

    if isinstance(a_many, m.Any) and not a_prefix and not a_suffix:
        a_prefix, a_suffix = (a_many,) * len(b_prefix), (a_many,) * len(b_suffix)
        a_many = b_many

    head = min(len(a_prefix), len(b_prefix))
    pairs: list[tuple[m.MetaType, m.MetaType]] = list(zip(a_prefix[:head], b_prefix[:head]))
    a_prefix, b_prefix = a_prefix[head:], b_prefix[head:]
    if a_many is None:
        a_prefix, a_suffix = (), a_prefix
    if b_many is None:
        b_prefix, b_suffix = (), b_prefix

    tail = min(len(a_suffix), len(b_suffix))
    if tail:
        pairs += zip(a_suffix[-tail:], b_suffix[-tail:])
        a_suffix, b_suffix = a_suffix[:-tail], b_suffix[:-tail]

    a_ts, b_ts = (*a_prefix, *a_suffix), (*b_prefix, *b_suffix)
    a_rest, b_rest = m.Tuple.make(a_prefix, a_many, a_suffix), m.Tuple.make(b_prefix, b_many, b_suffix)

    if isinstance(b_many, solve.UnsolvedTuple):
        if b_ts:
            return m.NotIsSubType(a, b, "{a} could be shorter than {b}")
        solver.add(a_rest, b_rest)
    elif isinstance(a_many, solve.UnsolvedTuple):
        if isinstance(b_many, m.TypeVarTuple | None):
            if a_ts:
                return m.NotIsSubType(a, b, "{a} could be longer than {b}")
        else:
            pairs += ((u, b_many) for u in a_ts)
        solver.add(m.Tuple.make((), a_many), b_rest)
    elif isinstance(a_many, m.TypeVarTuple) and a_many == b_many:
        if a_ts or b_ts:
            return m.NotIsSubType(a, b, "{a} is not the same length as {b}")
    elif isinstance(b_many, m.TypeVarTuple):
        return m.NotIsSubType(a, b, "{b} could be of any length, and of any types")
    elif b_many is None:
        if a_many is not None:
            return m.NotIsSubType(a, b, "cannot compare non-static-tuple {a} to static-tuple {b}")
        if a_ts or b_ts:
            return m.NotIsSubType(a, b, "{a} is not the same length as {b}")
    elif a_many is None:
        if b_ts:
            return m.NotIsSubType(a, b, "{a} is not the same length as {b}")
        pairs += ((u, b_many) for u in a_ts)
    else:
        item = constants.OBJECT if isinstance(a_many, m.TypeVarTuple) else a_many
        pairs += ((m.Tuple.make((*a_prefix, *[item] * n, *a_suffix)), b_rest) for n in range(len(b_ts) + 2))

    return pairs


def align_type_vars(
    type_vars: tuple[m.TypeVar | m.TypeVarTuple | m.ParamSpec, ...],
    args: m.Tuple,
) -> tuple[m.MetaType, ...]:
    """What each of `type_vars` is, in order, when eg: a class that has them is specialized with `args`."""
    prefix, many, suffix = args.prefix, args.many, args.suffix

    index = next((i for i, v in enumerate(type_vars) if isinstance(v, m.TypeVarTuple)), None)
    if index is None:
        if many is None and len(prefix) == len(type_vars):
            return prefix
        return (m.Error("Wrong number of TypeVar args"),)

    type_var = type_vars[index]
    assert isinstance(type_var, m.TypeVarTuple)
    left, right = index, len(type_vars) - index - 1
    if many is None:
        prefix, suffix = prefix[:left], prefix[left:]
    elif not isinstance(many, m.TypeVarTuple):  # `*tuple[int, ...]` is as many `int`s as are needed, `*Ts` is not
        prefix = (*prefix, *[many] * (left - len(prefix)))
        suffix = (*[many] * (right - len(suffix)), *suffix)
    if len(prefix) < left or len(suffix) < right:
        return (m.Error("Wrong number of TypeVar args"),)

    packed = m.Tuple.make(prefix[left:], many, suffix[: len(suffix) - right])
    if packed == m.Tuple.make(()) and type_var.default is not None:  # as `typing` has it at runtime
        packed = type_var.default

    return (*prefix[:left], packed, *suffix[len(suffix) - right :])


@dataclasses.dataclass
class ParamsNamed:
    positionals: tuple[m.Param, ...]
    keywords: dict[str, m.Param]
    after_positionals: m.Tuple


def params_named(params: m.Params | m.Concatenate) -> ParamsNamed:
    if isinstance(params, m.Concatenate):
        return ParamsNamed(
            positionals=params.positional,
            keywords={},
            after_positionals=m.Tuple.make(),
        )
    return ParamsNamed(
        positionals=(*params.positional, *params.either, *(m.Param(None, t) for t in params.args.prefix)),
        keywords={p.name: p for p in (*params.either, *params.keyword) if p.name is not None},
        after_positionals=dataclasses.replace(params.args, prefix=()),
    )


def prepend[T: m.Params | m.Concatenate](params: T, t: m.MetaType) -> T:
    return dataclasses.replace(params, positional=(m.Param(None, t), *params.positional))


def first_rest[T: m.Params | m.Concatenate](params: T) -> tuple[m.MetaType, T]:
    if params.positional:
        return params.positional[0].t, dataclasses.replace(params, positional=params.positional[1:])
    if isinstance(params, m.Params):
        if params.either:
            return params.either[0].t, dataclasses.replace(params, either=params.either[1:])
        args = params.args
        if args.prefix:
            return args.prefix[0], dataclasses.replace(params, args=dataclasses.replace(args, prefix=args.prefix[1:]))
        if args.each is not None:
            return args.each, params  # `*args: int` takes any number more of them
    raise NotImplementedError()  # FUTURE: the first of `*args: *Ts`, or of `P`
