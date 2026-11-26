from __future__ import annotations
from functools import cache

from slypy import metatypes as m


OBJECT = m.ClassName("builtins->object")
FUNCTION_TYPE = m.ClassName("types->FunctionType")
NONE_TYPE = m.ClassName("builtins->NoneType")
BOOL = m.ClassName("builtins->bool")
INT = m.ClassName("builtins->int")
FLOAT = m.ClassName("builtins->float")
BYTES = m.ClassName("builtins->bytes")
STR = m.ClassName("builtins->str")
COMPLEX = m.ClassName("builtins->complex")
TUPLE = m.ClassName("builtins->tuple")
ENUM = m.ClassName("enum->Enum")
ITERATOR = m.ProtocolName("typing->Iterator")
ITERABLE = m.ProtocolName("typing->Iterable")

ANY = m.Any()
UNKNOWN = m.Unknown()
NEVER = m.Union(frozenset())  # note: raw constructor
ANY_STR = m.TypeVar(
    name="AnyStr",
    index=0,
    at=m.FnName("typing->AnyStr"),
    bound=(BYTES, STR),
    variance=m.Variance.INVARIANT,
)
LITERAL_STRING = m.LiteralString()
NO_RETURN = m.NoReturn()

NONE = m.Literal.make(None)
TRUE = m.Literal.make(True)
FALSE = m.Literal.make(False)

TUPLE_LEN = m.FnName("builtins->tuple.__len__")
TUPLE_INIT = m.FnName("builtins->tuple.__init__")


@cache
def registry_missing(
    kind: type[m.ClassName | m.ProtocolName | m.FnName | m.TypeAlias],
) -> m.Class | m.Protocol | m.Callable | m.Unknown:
    if issubclass(kind, m.ClassName):
        return m.Class(name=m.ClassName("slypy->BAD_NAME"), type_vars=(), bases=(), fields=())
    if issubclass(kind, m.ProtocolName):
        return m.Protocol(name=m.ProtocolName("slypy->BAD_NAME"), type_vars=(), bases=(), fields=())
    if issubclass(kind, m.FnName):
        return m.Callable(
            name=m.FnName("slypy->BAD_NAME"),
            type_vars=(),
            parameters=(m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="_", t=UNKNOWN),),
            returns=UNKNOWN,
        )
    if issubclass(kind, m.TypeAlias):
        return UNKNOWN
