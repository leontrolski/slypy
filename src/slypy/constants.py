from __future__ import annotations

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
ANY_PARAMS = m.Params(args=m.Tuple.make((), ANY), kwargs=ANY)  # `...`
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

TYPED_DICT = m.ClassName("typing->_TypedDict")
TYPED_DICT_INIT = m.FnName("typing->_TypedDict.__init__")
TYPED_DICT_OPEN = m.DictField("__extra_items__", OBJECT, required=False, readonly=True)
TYPED_DICT_CLOSED = m.DictField("__extra_items__", NEVER, required=False)


def registry_missing(
    name: m.ClassName | m.ProtocolName | m.TypedDictName | m.FnName | m.TypeAlias,
) -> m.Class | m.Protocol | m.TypedDict | m.Callable | m.Error:
    error = m.Error(f"Missing name: {name.absolute_name}")
    if isinstance(name, m.ClassName):
        return m.Class(
            name=m.ClassName("slypy->BAD_NAME"),
            type_vars=(),
            bases=(),
            fields=(m.Field("_", error),),
        )
    if isinstance(name, m.ProtocolName):
        return m.Protocol(
            name=m.ProtocolName("slypy->BAD_NAME"),
            type_vars=(),
            bases=(),
            fields=(m.Field("_", error),),
        )
    if isinstance(name, m.TypedDictName):
        return m.TypedDict(
            name=m.TypedDictName("slypy->BAD_NAME"),
            type_vars=(),
            bases=(),
            fields=(m.DictField("_", error),),
        )
    if isinstance(name, m.FnName):
        return m.Callable(
            name=m.FnName("slypy->BAD_NAME"),
            type_vars=(),
            parameters=m.Params(either=(m.Param("_", error),)),
            returns=error,
        )
    if isinstance(name, m.TypeAlias):
        return error


BAD_INIT = m.Callable(
    name=m.FnName("slypy->BAD_INIT"),
    type_vars=(),
    parameters=m.Params(either=(m.Param("_", UNKNOWN),)),
    returns=UNKNOWN,
)
