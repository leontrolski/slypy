from __future__ import annotations

import dataclasses
import itertools

from slypy import metatypes as m


POSITIONAL_ONLY = m.ParameterKind.POSITIONAL_ONLY
POSITIONAL_OR_KEYWORD = m.ParameterKind.POSITIONAL_OR_KEYWORD
VAR_POSITIONAL = m.ParameterKind.VAR_POSITIONAL
KEYWORD_ONLY = m.ParameterKind.KEYWORD_ONLY
VAR_KEYWORD = m.ParameterKind.VAR_KEYWORD


def align_parameters(a: m.Callable, b: m.Callable) -> list[tuple[m.Parameter, m.Parameter]] | m.NotIsSubType:
    if isinstance(a.parameters, m.AnyParameters) or isinstance(b.parameters, m.AnyParameters):
        return []  # `...` is compatible with any parameters, in both directions
    ap, bp = _split_parameters(a.parameters), _split_parameters(b.parameters)

    # `a` must accept every positional argument a caller of `b` might pass.
    if bp.var_pos is not None and ap.var_pos is None:
        return m.NotIsSubType(a, b, "{a} does not accept *args")
    if ap.var_pos is None and len(ap.pos) < len(bp.pos):
        return m.NotIsSubType(a, b, "{a} accepts too few positional parameters")

    b_min_pos = sum(1 for p in bp.pos if p.kind is POSITIONAL_ONLY and not p.has_default)
    b_req_kw_names = {name for name, p in bp.kw.items() if p.kind is KEYWORD_ONLY and not p.has_default}
    b_pos_indices = {p.name: i for i, p in enumerate(bp.pos) if p.name is not None}

    for i, a_param in enumerate(ap.pos):
        if a_param.has_default:
            continue
        if a_param.kind is POSITIONAL_ONLY:
            if b_min_pos <= i:
                return m.NotIsSubType(a, b, "{a} requires more positional parameters than {b} provides")
        elif a_param.name is not None and a_param.name not in b_req_kw_names:
            b_param = bp.kw.get(a_param.name)
            is_req_pos_or_kw = b_param and b_param.kind is POSITIONAL_OR_KEYWORD and not b_param.has_default
            if (b_pos_indices[a_param.name] < i) if is_req_pos_or_kw else (b_min_pos <= i):
                return m.NotIsSubType(a, b, f"{{b}} does not always provide parameter {a_param.name}")

    for name, a_param in ap.kw.items():
        if a_param.kind is KEYWORD_ONLY and not a_param.has_default and name not in b_req_kw_names:
            return m.NotIsSubType(a, b, f"{{b}} does not always provide keyword {name}")

    for i, a_param in enumerate(ap.pos if bp.var_pos is not None else ap.pos[: len(bp.pos)]):
        if a_param.kind is not POSITIONAL_OR_KEYWORD or a_param.name is None:
            continue
        b_param = bp.kw.get(a_param.name) or bp.var_kw  # what takes this name as a keyword in `b`
        if b_param is not None and (b_param.kind is not POSITIONAL_OR_KEYWORD or i < b_pos_indices[a_param.name]):
            return m.NotIsSubType(a, b, f"{{b}} can provide parameter {a_param.name} twice")

    pairs: list[tuple[m.Parameter, m.Parameter]] = []
    limit = max(len(bp.pos), len(ap.pos)) if bp.var_pos is not None else len(bp.pos)

    for a_param_, b_param_ in itertools.zip_longest(ap.pos[:limit], bp.pos[:limit], fillvalue=None):
        a_param_ = a_param_ or ap.var_pos
        b_param_ = b_param_ or bp.var_pos
        if a_param_ is None or b_param_ is None:
            return m.NotIsSubType(a, b, "{a} accepts too few positional parameters")
        if a_param_.kind is b_param_.kind is POSITIONAL_OR_KEYWORD and a_param_.name != b_param_.name:
            return m.NotIsSubType(a, b, "{a} and {b} use different positional parameter names")
        pairs.append((a_param_, b_param_))

    if bp.var_pos is not None and ap.var_pos is not None:
        pairs.append((ap.var_pos, bp.var_pos))

    for name, b_param in bp.kw.items():
        if a_param_ := ap.kw.get(name) or ap.var_kw:
            pairs.append((a_param_, b_param))
        else:
            return m.NotIsSubType(a, b, f"{{a}} missing keyword parameter {name}")

    if bp.var_kw is not None:
        if ap.var_kw is None:
            return m.NotIsSubType(a, b, "{a} does not accept **kwargs")
        pairs.append((ap.var_kw, bp.var_kw))
        pairs.extend((a_param, bp.var_kw) for name, a_param in ap.kw.items() if name not in bp.kw)

    return pairs


@dataclasses.dataclass(slots=True)
class SplitParameters:
    var_pos: m.Parameter | None = None
    var_kw: m.Parameter | None = None
    pos: list[m.Parameter] = dataclasses.field(default_factory=list)
    kw: dict[str, m.Parameter] = dataclasses.field(default_factory=dict)


def _split_parameters(parameters: tuple[m.Parameter, ...]) -> SplitParameters:
    split = SplitParameters()
    for p in parameters:
        if p.kind is VAR_POSITIONAL:
            split.var_pos = p
        elif p.kind is VAR_KEYWORD:
            split.var_kw = p
        elif p.kind in {POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD}:
            split.pos.append(p)
        if p.name is not None and p.kind in {KEYWORD_ONLY, POSITIONAL_OR_KEYWORD}:
            split.kw[p.name] = p
    return split
