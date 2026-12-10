import types
import typing

from slypy import metatypes as m, runtime
from slypy.check import subtype

# Deliberately shares a name with the `T`s in the test modules
T = typing.TypeVar("T")


def id_repr(o: object) -> str:
    if isinstance(o, list | tuple):
        return f"[{', '.join(id_repr(n) for n in o)}]"
    if isinstance(o, type | types.FunctionType):
        return o.__name__
    if args := typing.get_args(o):
        return f"{id_repr(typing.get_origin(o))}[{', '.join(id_repr(arg) for arg in args)}]"
    return repr(o)


def registry(*ts: object) -> tuple[m.Registry, runtime.Scope]:
    r = m.Registry()
    s = runtime.Scope()
    for t in ts:
        runtime.convert_and_add(r, s, t)
    return r, s


def issubtype(r: m.Registry, s: runtime.Scope, a: object, b: object) -> m.NotIsSubType | None:
    a_meta = runtime.convert_and_add(r, s, a)
    b_meta = runtime.convert_and_add(r, s, b)
    return subtype.issubtype(r, a_meta, b_meta)


def issubtype_attr(r: m.Registry, s: runtime.Scope, a: object, attr: str, b: object) -> m.NotIsSubType | None:
    a_meta = runtime.convert_and_add(r, s, a)
    b_meta = runtime.convert_and_add(r, s, b)
    return subtype.issubtype(r, m.GetAttr(a_meta, attr), b_meta)
