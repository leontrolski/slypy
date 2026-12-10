from __future__ import annotations

import decimal
import enum
import types
from typing import Annotated, Callable, ClassVar, Generic, Literal, NewType, Optional, Protocol, Self, TypeVar
from slypy import helpers as sly_helpers, metatypes as m, runtime

import pytest
from slypy.typeshed import builtins
from tests import helpers


def f(x: int, *, y) -> int: ...  # type: ignore
def g(): ...  # type: ignore


class MyEnum(enum.Enum):
    A = "a"
    B = "b"
    C = "c"


class Bar:
    x: str
    y: int


class Recursive:
    z: int
    parent: Recursive | None = None
    children: list[Recursive] = []


class Baz:
    a: str
    b: float


class MyClass:
    class_var: ClassVar[int]
    bool_: bool
    literal: Literal["one", "two"]
    literal_enum: Literal[MyEnum.A, MyEnum.B]
    int_or_none: int | None
    optional: Annotated[Optional[float], "Blergg"]
    decimal_: decimal.Decimal
    none: None
    object_: Bar
    array_of_objects: list[Bar]
    recursive: Recursive
    union_array: list[int | None]
    function: Callable[[int], int]

    def method(self, a: int) -> str: ...  # type: ignore

    @classmethod
    def class_method(cls, b: int) -> Self: ...  # type: ignore

    @staticmethod
    def static_method(c: int) -> str: ...  # type: ignore


def test_typeshed_int() -> None:
    r, s = helpers.registry()
    name = runtime.convert_and_add(r, s, builtins.int)
    assert name == m.ClassName("builtins->int")
    assert r.get(name) == m.Class(  # type: ignore
        name=m.ClassName(absolute_name="builtins->int"),
        type_vars=(),
        bases=(m.ClassName(absolute_name="builtins->object"),),
        fields=(
            m.Field(
                "__add__",
                m.Method(fn=m.FnName(absolute_name="builtins->int.__add__")),
            ),
        ),
    )


def test_typeshed_list() -> None:
    r, s = helpers.registry()
    name = runtime.convert_and_add(r, s, builtins.list)
    assert name == m.ClassName("builtins->list")
    assert r.get(name) == m.Class(  # type: ignore
        type_vars=(
            m.TypeVar(
                name="T",
                index=0,
                at=m.ClassName(absolute_name="builtins->list"),
                bound=m.Intersection.make(),
                variance=m.Variance.INFER_VARIANCE,
            ),
        ),
        name=m.ClassName(absolute_name="builtins->list"),
        bases=(m.ClassName(absolute_name="builtins->object"),),
        fields=(
            m.Field(
                "append",
                m.Method(fn=m.FnName(absolute_name="builtins->list.append")),
            ),
            m.Field(
                "__iter__",
                m.Method(fn=m.FnName(absolute_name="builtins->list.__iter__")),
            ),
        ),
    )


@pytest.mark.parametrize(
    "ts",
    [
        (),
        (builtins.int, builtins.object),
        (builtins.object, builtins.int),
        (object, int),
    ],
    ids=helpers.id_repr,
)
def test_typeshed_builtins(ts: tuple[type[object], ...]) -> None:
    # A builtin is converted as its stub in the typeshed, whichever of them comes first
    r, s = helpers.registry(*ts)
    int_, object_ = m.ClassName("builtins->int"), m.ClassName("builtins->object")
    assert r.get(runtime.assert_name_class(runtime.convert_and_add(r, s, Bar))).bases == (object_,)
    assert r.get(int_).bases == (object_,)
    assert [field.name for field in r.get(int_).fields] == ["__add__"]
    # The stub of `object` has the real one as its base, which is itself
    assert r.get(object_).bases == ()
    assert [field.name for field in r.get(object_).fields] == list(runtime.methods(builtins.object))
    assert "__init__" in runtime.methods(builtins.object)


def test_typeshed_function_type() -> None:
    # Like `Iterator`, it is only in the registry once it is added, a function or a `Callable` does not add it
    r, s = helpers.registry(f, Callable[[int], int])
    function = m.ClassName("types->FunctionType")
    assert function not in r
    # The real one, which is `builtins.function` at runtime, is converted as its stub
    assert runtime.convert_and_add(r, s, types.FunctionType) == function
    assert r.get(function).bases == (m.ClassName("builtins->object"),)
    assert [field.name for field in r.get(function).fields] == ["__name__", "__qualname__", "__module__"]


def test_function() -> None:
    r, s = helpers.registry()
    int_name = runtime.assert_name_class(runtime.convert_and_add(r, s, builtins.int))

    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, f))
    assert name == m.FnName("tests.runtime.test_convert->f")
    assert r.get(name) == m.Callable(
        name=name,
        type_vars=(),
        parameters=m.Params(either=(m.Param("x", int_name),), keyword=(m.Param("y", m.Unknown()),)),
        returns=int_name,
    )

    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, g))
    assert name == m.FnName("tests.runtime.test_convert->g")
    assert r.get(name) == m.Callable(
        name=name,
        type_vars=(),
        parameters=m.Params(),
        returns=m.Unknown(),
    )


def none(x: None, y: list[None], z: tuple[None, ...]) -> None: ...


def test_none() -> None:
    r, s = helpers.registry(builtins.NoneType, builtins.list)
    none_name = m.ClassName("builtins->NoneType")

    # `None` is always `NoneType`, `typing` only translates it for some annotations
    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, none))
    assert r.get(name) == m.Callable(
        name=name,
        type_vars=(),
        parameters=m.Params(
            either=(
                m.Param("x", none_name),
                m.Param("y", m.Specialized(m.ClassName("builtins->list"), m.Tuple.make((none_name,)))),
                m.Param("z", m.Tuple.make((), none_name)),
            ),
        ),
        returns=none_name,
    )
    assert runtime.convert_and_add(r, s, None) == none_name
    assert runtime.convert_and_add(r, s, type(None)) == none_name
    assert runtime.convert_and_add(r, s, type[None]) == m.Type(none_name)
    assert runtime.convert_and_add(r, s, int | None) == m.Union.make(m.ClassName("builtins->int"), none_name)
    assert runtime.convert_and_add(r, s, Callable[[None], None]) == m.Callable(
        parameters=m.Params(positional=(m.Param(None, none_name),)),
        returns=none_name,
    )


def test_cls() -> None:
    r, s = helpers.registry()
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, MyClass))
    assert r.get(name) == m.Class(
        m.ClassName("tests.runtime.test_convert->MyClass"),
        (),
        (m.ClassName("builtins->object"),),
        (
            m.Field("class_var", m.ClassName("builtins->int"), class_var=True),
            m.Field("bool_", m.ClassName("builtins->bool")),
            m.Field("literal", m.Union.make(m.Literal.make("one"), m.Literal.make("two"))),
            m.Field(
                "literal_enum",
                m.Union.make(
                    m.Literal.make(
                        m.EnumValue(
                            runtime.get_name(MyEnum),  # type: ignore[arg-type]
                            "A",
                            "a",
                        )
                    ),
                    m.Literal.make(
                        m.EnumValue(
                            runtime.get_name(MyEnum),  # type: ignore[arg-type]
                            "B",
                            "b",
                        )
                    ),
                ),
            ),
            m.Field("int_or_none", m.Union.make(m.ClassName("builtins->int"), m.ClassName("builtins->NoneType"))),
            m.Field("optional", m.Union.make(m.ClassName("builtins->float"), m.ClassName("builtins->NoneType"))),
            m.Field("decimal_", m.ClassName("decimal->Decimal")),
            m.Field("none", m.ClassName("builtins->NoneType")),
            m.Field("object_", m.ClassName("tests.runtime.test_convert->Bar")),
            m.Field(
                "array_of_objects",
                m.Specialized(
                    m.ClassName("builtins->list"),
                    m.Tuple.make((m.ClassName("tests.runtime.test_convert->Bar"),)),
                ),
            ),
            m.Field("recursive", m.ClassName("tests.runtime.test_convert->Recursive")),
            m.Field(
                "union_array",
                m.Specialized(
                    m.ClassName("builtins->list"),
                    m.Tuple.make((m.Union.make(m.ClassName("builtins->int"), m.ClassName("builtins->NoneType")),)),
                ),
            ),
            m.Field(
                "function",
                m.Callable(
                    position=sly_helpers.NO_POSITION,
                    parameters=m.Params(positional=(m.Param(None, m.ClassName("builtins->int")),)),
                    returns=m.ClassName("builtins->int"),
                ),
            ),
            m.Field(
                "method",
                m.Method(fn=m.FnName("tests.runtime.test_convert->MyClass.method")),
            ),
            m.Field(
                "class_method",
                m.Method(kind="classmethod", fn=m.FnName("tests.runtime.test_convert->MyClass.class_method")),
            ),
            m.Field(
                "static_method",
                m.Method(kind="staticmethod", fn=m.FnName("tests.runtime.test_convert->MyClass.static_method")),
            ),
        ),
    )

    name = runtime.assert_name_class(runtime.convert_and_add(r, s, Recursive))
    assert r.get(name) == m.Class(
        m.ClassName("tests.runtime.test_convert->Recursive"),
        (),
        (m.ClassName("builtins->object"),),
        (
            m.Field("z", runtime.get_name(int)),
            m.Field(
                "parent",
                m.Union.make(m.ClassName("tests.runtime.test_convert->Recursive"), runtime.get_name(type(None))),
            ),
            m.Field(
                "children",
                m.Specialized(
                    runtime.get_name(list),  # type: ignore[arg-type]
                    m.Tuple.make((m.ClassName("tests.runtime.test_convert->Recursive"),)),
                ),
            ),
        ),
    )


class MyProtocol(Protocol):
    x: int

    @property
    def y(self) -> str: ...


def test_protocol() -> None:
    r, s = helpers.registry()
    name = runtime.assert_name_protocol(runtime.convert_and_add(r, s, MyProtocol))
    assert r.get(name) == m.Protocol(
        m.ProtocolName("tests.runtime.test_convert->MyProtocol"),
        (),
        (),
        (
            m.Field("x", m.ClassName("builtins->int")),
            m.Field(
                "y",
                m.Method(kind="property", fn=m.FnName("tests.runtime.test_convert->MyProtocol.y")),
                readonly=True,
            ),
        ),
    )


T = TypeVar("T", bound=int)
U = TypeVar("U")


class MyGeneric(Generic[T]):
    x: T


class MyGenericNewStyle[T: int](float):
    x: T


class MyGenericProtocolNoT(Protocol):
    x: int


TIntOrFloat = TypeVar("TIntOrFloat", int, float)


class MyGenericProtocol(Protocol[TIntOrFloat]):
    x: TIntOrFloat


class MyGenericNewStyleProtocol[T: int](Protocol):
    x: T


class ListOfInts(list[int]): ...


def test_generic() -> None:
    r = m.Registry()
    s = runtime.Scope(at=m.ClassName("brr"))

    assert runtime.get_bases(r, s, MyGeneric, "class") == runtime.Bases(
        bases=(m.ClassName("builtins->object"),),
        type_vars=(
            m.TypeVar(
                name="T",
                index=0,
                at=m.ClassName("brr"),
                bound=m.ClassName("builtins->int"),
                variance=m.Variance.INVARIANT,
            ),
        ),
    )
    assert runtime.get_bases(r, s, MyGenericNewStyle, "class") == runtime.Bases(
        bases=(m.ClassName("builtins->float"),),
        type_vars=(
            m.TypeVar(
                name="T",
                index=0,
                at=m.ClassName("brr"),
                bound=m.ClassName("builtins->int"),
                variance=m.Variance.INFER_VARIANCE,
            ),
        ),
    )
    assert runtime.get_bases(r, s, MyGenericProtocolNoT, "protocol") == runtime.Bases(
        bases=(),
        type_vars=(),
    )
    assert runtime.get_bases(r, s, MyGenericProtocol, "protocol") == runtime.Bases(
        bases=(),
        type_vars=(
            m.TypeVar(
                name="TIntOrFloat",
                index=0,
                at=m.ClassName("brr"),
                bound=(
                    m.ClassName("builtins->int"),
                    m.ClassName("builtins->float"),
                ),
                variance=m.Variance.INVARIANT,
            ),
        ),
    )
    assert runtime.get_bases(r, s, MyGenericNewStyleProtocol, "protocol") == runtime.Bases(
        bases=(),
        type_vars=(
            m.TypeVar(
                name="T",
                index=0,
                at=m.ClassName("brr"),
                bound=m.ClassName("builtins->int"),
                variance=m.Variance.INFER_VARIANCE,
            ),
        ),
    )
    assert runtime.get_bases(r, s, ListOfInts, "class") == runtime.Bases(
        bases=(
            m.Specialized(
                m.ClassName("builtins->list"),
                m.Tuple.make((m.ClassName("builtins->int"),)),
            ),
        ),
        type_vars=(),
    )

    name = runtime.assert_name_class(runtime._convert_and_add(r, s, MyGeneric))
    assert r.get(name) == m.Class(
        m.ClassName("tests.runtime.test_convert->MyGeneric"),
        (
            m.TypeVar(
                name="T",
                index=0,
                at=m.ClassName("tests.runtime.test_convert->MyGeneric"),
                bound=m.ClassName("builtins->int"),
                variance=m.Variance.INVARIANT,
            ),
        ),
        (m.ClassName("builtins->object"),),
        (
            m.Field(
                "x",
                m.TypeVar(
                    name="T",
                    index=0,
                    at=m.ClassName("tests.runtime.test_convert->MyGeneric"),
                    bound=m.ClassName("builtins->int"),
                    variance=m.Variance.INVARIANT,
                ),
            ),
        ),
    )


def test_type_var_variance() -> None:
    # A `TypeVar` is what it is declared as, only that of a `class X[T]` is inferred
    r = m.Registry()
    s = runtime.Scope(at=m.ClassName("brr"))
    [inferred] = runtime.get_type_params(MyGenericNewStyle)
    assert isinstance(inferred, TypeVar)
    type_vars = (U, TypeVar("TCo", covariant=True), TypeVar("TContra", contravariant=True), inferred)
    assert [runtime.convert_type_var(r, s, t).variance for t in type_vars] == [
        m.Variance.INVARIANT,
        m.Variance.COVARIANT,
        m.Variance.CONTRAVARIANT,
        m.Variance.INFER_VARIANCE,
    ]


def f_with_generic(x: T) -> T:
    return x


def f_with_generic_new_style[V](x: V) -> tuple[V, ...]:
    return (x,)


def test_generic_functions() -> None:
    r, s = helpers.registry()

    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, f_with_generic))
    assert r.get(name) == m.Callable(
        name=m.FnName("tests.runtime.test_convert->f_with_generic"),
        type_vars=(
            m.TypeVar(
                name="T",
                index=0,
                at=m.FnName("tests.runtime.test_convert->f_with_generic"),
                bound=m.ClassName("builtins->int"),
                variance=m.Variance.INVARIANT,
            ),
        ),
        parameters=m.Params(
            either=(
                m.Param(
                    "x",
                    m.TypeVar(
                        name="T",
                        index=0,
                        at=m.FnName("tests.runtime.test_convert->f_with_generic"),
                        bound=m.ClassName("builtins->int"),
                        variance=m.Variance.INVARIANT,
                    ),
                ),
            ),
        ),
        returns=m.TypeVar(
            name="T",
            index=0,
            at=m.FnName("tests.runtime.test_convert->f_with_generic"),
            bound=m.ClassName("builtins->int"),
            variance=m.Variance.INVARIANT,
        ),
    )

    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, f_with_generic_new_style))
    assert r.get(name) == m.Callable(
        name=m.FnName("tests.runtime.test_convert->f_with_generic_new_style"),
        type_vars=(
            m.TypeVar(
                name="V",
                index=0,
                at=m.FnName("tests.runtime.test_convert->f_with_generic_new_style"),
                bound=m.Intersection.make(),
                variance=m.Variance.INFER_VARIANCE,
            ),
        ),
        parameters=m.Params(
            either=(
                m.Param(
                    "x",
                    m.TypeVar(
                        name="V",
                        index=0,
                        at=m.FnName("tests.runtime.test_convert->f_with_generic_new_style"),
                        bound=m.Intersection.make(),
                        variance=m.Variance.INFER_VARIANCE,
                    ),
                ),
            ),
        ),
        returns=m.Tuple.make(
            (),
            m.TypeVar(
                name="V",
                index=0,
                at=m.FnName("tests.runtime.test_convert->f_with_generic_new_style"),
                bound=m.Intersection.make(),
                variance=m.Variance.INFER_VARIANCE,
            ),
        ),
    )


class MyGenericWithMethods(Generic[T]):
    def f(self) -> list[T]:
        return []

    def g(self, x: U) -> list[U]:
        return [x]


def test_generic_with_methods() -> None:
    r, s = helpers.registry()
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, MyGenericWithMethods))
    assert r.get(name) == m.Class(
        m.ClassName("tests.runtime.test_convert->MyGenericWithMethods"),
        (
            m.TypeVar(
                name="T",
                index=0,
                at=m.ClassName("tests.runtime.test_convert->MyGenericWithMethods"),
                bound=m.ClassName("builtins->int"),
                variance=m.Variance.INVARIANT,
            ),
        ),
        (m.ClassName("builtins->object"),),
        (
            m.Field(
                "f",
                m.Method(fn=m.FnName("tests.runtime.test_convert->MyGenericWithMethods.f")),
            ),
            m.Field(
                "g",
                m.Method(fn=m.FnName("tests.runtime.test_convert->MyGenericWithMethods.g")),
            ),
        ),
    )


UserId = NewType("UserId", int)
AdminId = NewType("AdminId", UserId)


def test_new_type() -> None:
    r, s = helpers.registry()
    int_name = runtime.assert_name_class(runtime.convert_and_add(r, s, builtins.int))

    # A class with what it is a new type of as its base, and an `__init__` that takes one of those
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, UserId))
    init = m.FnName("tests.runtime.test_convert->UserId.__init__")
    assert name == m.ClassName("tests.runtime.test_convert->UserId")
    assert r.get(name) == m.Class(name, (), (int_name,), (m.Field("__init__", m.Method(fn=init)),))
    assert r.get(init) == m.Callable(
        name=init,
        parameters=m.Params(either=(m.Param("self", m.Unknown()), m.Param("item", int_name))),
        returns=m.ClassName("builtins->NoneType"),
    )

    admin = runtime.assert_name_class(runtime.convert_and_add(r, s, AdminId))
    assert r.get(admin).bases == (name,)
    assert runtime.convert_and_add(r, s, list[UserId]) == m.Specialized(
        m.ClassName("builtins->list"), m.Tuple.make((name,))
    )
    assert runtime.convert_and_add(r, s, type[UserId]) == m.Type(name)


type LinkedList = tuple[int, LinkedList | None]


def test_annotated_stripped() -> None:
    r, s = helpers.registry(builtins.int, builtins.list)
    int_name = m.ClassName("builtins->int")

    assert runtime.convert_and_add(r, s, Annotated[int, "count"]) == int_name

    meta = runtime.convert_and_add(r, s, Annotated[list[int], "items"])
    assert meta == m.Specialized(m.ClassName("builtins->list"), m.Tuple.make((int_name,)))
    assert meta.position.runtime_object == Annotated[list[int], "items"]

    meta = runtime.convert_and_add(r, s, Annotated[Annotated[list[int], "inner"], "outer"])
    assert meta == m.Specialized(m.ClassName("builtins->list"), m.Tuple.make((int_name,)))
    assert meta.position.runtime_object == Annotated[Annotated[list[int], "inner"], "outer"]


def test_annotated_field_runtime_object() -> None:
    r, s = helpers.registry()
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, MyClass))
    fields = {field.name: field for field in r.get(name).fields}
    optional = fields["optional"].t
    assert optional == m.Union.make(m.ClassName("builtins->float"), m.ClassName("builtins->NoneType"))
    assert optional.position.runtime_object == Annotated[Optional[float], "Blergg"]


def test_recursive_type_alias() -> None:
    r, s = helpers.registry(builtins.int)
    a_meta = runtime.convert_and_add(r, s, LinkedList)
    assert a_meta == m.TypeAlias(absolute_name="tests.runtime.test_convert->LinkedList")

    assert r.get(m.TypeAlias(absolute_name="tests.runtime.test_convert->LinkedList")) == m.Tuple.make(
        (
            m.ClassName(absolute_name="builtins->int"),
            m.Union(
                ts=frozenset(
                    {
                        m.TypeAlias(absolute_name="tests.runtime.test_convert->LinkedList"),
                        m.ClassName(absolute_name="builtins->NoneType"),
                    }
                )
            ),
        )
    )
