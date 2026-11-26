import dataclasses
import typing

import pytest
from slypy import metatypes as m, runtime
from slypy.check import concrete
from slypy.typeshed import builtins, types
from tests import helpers

OBJECT_KEYS = set(runtime.methods(builtins.object))


# Need to also check eg:
# class list[T]:
#     def __iter__(self) -> typing.Iterator[T]: ...  # type: ignore
# class Foo[T]:
#     def bar[V](self, v: V) -> tuple[T, V]: ...


def test_specialize_class_method() -> None:
    r, s = helpers.registry(builtins.list)
    ts = concrete.concrete(
        r,
        m.ClassSpecialized(
            m.ClassName("builtins->list"),
            (m.ClassName("X"),),
        ),
    ).attributes
    assert ts["__iter__"] == concrete.ConcreteField(
        m.Callable(
            name=m.FnName("builtins->list.__iter__"),
            type_vars=(),
            parameters=(),
            returns=m.ProtocolSpecialized(
                m.ProtocolName("typing->Iterator"),
                (m.ClassName("X"),),
            ),
        ),
    )


class A[T]:
    x: int
    y: str

    tee: T

    def get_tee(self) -> T:
        return self.tee


class B:
    x: str


class C(A[str], B):  # type: ignore
    z: float


class D(B, A[str]):  # type: ignore
    z: float


class E(B, A[int]):
    x: float  # type: ignore


def test_all_ts() -> None:
    r, s = helpers.registry()
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, C))
    t = r.get(name)
    assert isinstance(t, m.Class)
    assert {field.name for field in t.fields} == {"z"}

    ts = concrete.concrete(r, name).attributes
    assert ts.keys() == {"x", "y", "z", "tee", "get_tee"} | OBJECT_KEYS
    assert ts["x"] == concrete.ConcreteField(m.ClassName("builtins->int"))
    assert ts["tee"] == concrete.ConcreteField(m.ClassName("builtins->str"))
    assert ts["get_tee"] == concrete.ConcreteField(
        m.Callable(
            name=m.FnName(absolute_name="tests.check.test_attribute_map->A.get_tee"),
            type_vars=(),
            parameters=(),
            returns=m.ClassName(absolute_name="builtins->str"),
        ),
    )

    name = runtime.assert_name_class(runtime.convert_and_add(r, s, D))
    ts = concrete.concrete(r, name).attributes
    assert ts.keys() == {"x", "y", "z", "tee", "get_tee"} | OBJECT_KEYS
    assert ts["x"] == concrete.ConcreteField(m.ClassName("builtins->str"))

    name = runtime.assert_name_class(runtime.convert_and_add(r, s, E))
    ts = concrete.concrete(r, name).attributes
    assert ts.keys() == {"x", "y", "tee", "get_tee"} | OBJECT_KEYS
    assert ts["x"] == concrete.ConcreteField(m.ClassName("builtins->float"))
    assert ts["tee"] == concrete.ConcreteField(m.ClassName("builtins->int"))
    assert ts["get_tee"] == concrete.ConcreteField(
        m.Callable(
            name=m.FnName(absolute_name="tests.check.test_attribute_map->A.get_tee"),
            type_vars=(),
            parameters=(),
            returns=m.ClassName(absolute_name="builtins->int"),
        ),
    )


class Pair[T, U]:
    first: T
    second: U

    def rotate(self) -> "Pair[list[U], T]": ...  # type: ignore[empty-body]

    # result: return a
    def _own_type_vars_1(self) -> list[U]:
        return self.rotate().first


class Nest[T]:
    value: T

    def wrap(self) -> "Nest[list[T]]": ...  # type: ignore[empty-body]

    def nested(self) -> "Nest[typing.Self]": ...  # type: ignore[empty-body]

    # result: return a
    def _own_type_vars_2(self) -> list[T]:
        return self.wrap().value

    def _own_type_vars_3(self) -> typing.Self:
        return self.nested().value


def test_specialized_with_its_own_type_vars() -> None:
    # What `self.rotate()` and so on are in the body of the class: the type args mention what they are the type args of
    r, s = helpers.registry(builtins.list)
    list_ = m.ClassName("builtins->list")
    pair = runtime.assert_name_class(runtime.convert_and_add(r, s, Pair))
    nest = runtime.assert_name_class(runtime.convert_and_add(r, s, Nest))
    [a, b], [t] = r.get(pair).type_vars, r.get(nest).type_vars

    rotated = m.ClassSpecialized(pair, (m.ClassSpecialized(list_, (b,)), a))
    assert r.get(m.FnName(f"{pair.absolute_name}.rotate")).returns == rotated
    ts = concrete.concrete(r, rotated).attributes
    assert ts["first"] == concrete.ConcreteField(m.ClassSpecialized(list_, (b,)))
    assert ts["second"] == concrete.ConcreteField(a)

    wrapped = m.ClassSpecialized(nest, (m.ClassSpecialized(list_, (t,)),))
    assert r.get(m.FnName(f"{nest.absolute_name}.wrap")).returns == wrapped
    assert concrete.concrete(r, wrapped).attributes["value"] == concrete.ConcreteField(m.ClassSpecialized(list_, (t,)))

    # The `Self` of a type arg is not that of what it is the type arg of
    nested = m.ClassSpecialized(nest, (m.self_typevar(nest),))
    assert r.get(m.FnName(f"{nest.absolute_name}.nested")).returns == nested
    ts = concrete.concrete(r, nested).attributes
    assert ts["value"] == concrete.ConcreteField(m.self_typevar(nest))
    fn = m.FnName(f"{nest.absolute_name}.nested")
    assert ts["nested"] == concrete.ConcreteField(
        m.Callable(name=fn, parameters=(), returns=m.ClassSpecialized(nest, (nested,)))
    )


class Proto(typing.Protocol):
    p: int


class ProtoChild(Proto, typing.Protocol):
    q: int


class Implements(ProtoChild):
    p: int
    q: int


def test_mro() -> None:
    r, s = helpers.registry(builtins.tuple)
    int_, str_, object_ = m.ClassName("builtins->int"), m.ClassName("builtins->str"), m.ClassName("builtins->object")
    a = runtime.assert_name_class(runtime.convert_and_add(r, s, A))
    b = runtime.assert_name_class(runtime.convert_and_add(r, s, B))
    c = runtime.assert_name_class(runtime.convert_and_add(r, s, C))
    proto = runtime.assert_name_protocol(runtime.convert_and_add(r, s, Proto))
    proto_child = runtime.assert_name_protocol(runtime.convert_and_add(r, s, ProtoChild))
    implements = runtime.assert_name_class(runtime.convert_and_add(r, s, Implements))

    concrete_ = concrete.concrete(r, c)
    assert concrete_.name == c
    assert concrete_.mro == [c, m.ClassSpecialized(a, (str_,)), b, object_]
    # The class object has the same one as its instances
    assert concrete.concrete(r, m.Type(c)).mro == concrete_.mro

    # A class can have protocols as bases
    concrete_ = concrete.concrete(r, implements)
    assert concrete_.name == implements
    assert concrete_.mro == [implements, proto_child, proto, object_]

    assert concrete.concrete(r, proto_child) == concrete.Concrete(
        name=proto_child,
        mro=[proto_child, proto],
        attributes={"p": concrete.ConcreteField(int_), "q": concrete.ConcreteField(int_)},
    )

    # A tuple is the typeshed's `tuple`, of what is in it
    assert concrete.concrete(r, m.Tuple((int_,))).mro == [
        m.ClassSpecialized(m.ClassName("builtins->tuple"), (int_,)),
        object_,
    ]


type Id = int


class Root[T]:
    def f(self) -> object:
        return 1


class LeftAlias(Root[Id]): ...


class LeftStr(Root[str]): ...


class RightInt(Root[int]):
    def f(self) -> int:
        return 1


class Diamond(LeftAlias, RightInt): ...


class DiamondStr(LeftStr, RightInt): ...


# result: b = a
_mro_1: typing.Callable[[], int] = Diamond().f
_mro_2: typing.Callable[[], int] = DiamondStr().f


@pytest.mark.parametrize("cls", [Diamond, DiamondStr], ids=helpers.id_repr)
def test_mro_of_a_base_specialized_two_ways(cls: type[object]) -> None:
    # However `Root` is specialized it is the one class, which comes after `RightInt` that overrides `f`
    r, s = helpers.registry(builtins.int, builtins.str, builtins.object)
    concrete_ = concrete.concrete(r, runtime.assert_name_class(runtime.convert_and_add(r, s, cls)))
    origins = [name.t if isinstance(name, m.ClassSpecialized) else name for name in concrete_.mro]
    assert origins == [runtime.get_name(t) for t in cls.__mro__ if t is not typing.Generic]
    f = concrete_.attributes["f"].t
    assert isinstance(f, m.Callable) and f.returns == m.ClassName("builtins->int")


def test_mro_of_bases_missing_from_the_registry() -> None:
    # A class that is missing from the registry has nothing (see `test_object_attributes`), and so does a base
    r, s = helpers.registry(builtins.int)
    field = m.Field("x", m.ClassName("builtins->int"))
    missing_a, missing_b = m.ClassName("missing->A"), m.ClassName("missing->B")
    one, two = m.ClassName("module->One"), m.ClassName("module->Two")
    r.add(one, m.Class(one, (), (missing_a,), (field,)))
    r.add(two, m.Class(two, (), (missing_a, missing_b), (field,)))
    assert concrete.concrete(r, one).attributes.keys() == {"x"}
    assert concrete.concrete(r, two).attributes.keys() == {"x"}


@dataclasses.dataclass
class CountingRegistry(m.Registry):
    lookups: int = 0

    def get(self, n: typing.Any) -> typing.Any:
        self.lookups += 1
        return super().get(n)


def test_mro_of_stacked_diamonds() -> None:
    # 37 classes, each level of which is `class Left(Top)`, `class Right(Top)`, `class Bottom(Left, Right)` on top of
    # the last one. The mro of a base is only worked out once, or else the lookups double with each level.
    r = CountingRegistry()
    top = m.ClassName("ladder->Bottom0")
    r.add(top, m.Class(top, (), (), ()))
    for i in range(1, 13):
        left, right, bottom = (m.ClassName(f"ladder->{kind}{i}") for kind in ("Left", "Right", "Bottom"))
        r.add(left, m.Class(left, (), (top,), ()))
        r.add(right, m.Class(right, (), (top,), ()))
        r.add(bottom, m.Class(bottom, (), (left, right), ()))
        top = bottom
    mro = concrete.concrete(r, top).mro
    assert len(mro) == 37
    assert r.lookups <= len(mro) ** 2


class Eq:
    def __eq__(self, other: int) -> bool: ...  # type: ignore[override,empty-body]


def test_object_attributes() -> None:
    r, s = helpers.registry(builtins.tuple)
    int_, bool_ = m.ClassName("builtins->int"), m.ClassName("builtins->bool")
    eq = runtime.assert_name_class(runtime.convert_and_add(r, s, Eq))
    proto = runtime.assert_name_protocol(runtime.convert_and_add(r, s, Proto))
    implements = runtime.assert_name_class(runtime.convert_and_add(r, s, Implements))

    # Every class has the attributes of the typeshed's `object`, after those of the rest of its mro
    ts = concrete.concrete(r, eq).attributes
    assert ts.keys() == OBJECT_KEYS
    assert ts["__hash__"] == concrete.ConcreteField(
        m.Callable(name=m.FnName("builtins->object.__hash__"), parameters=(), returns=int_)
    )
    assert ts["__eq__"] == concrete.ConcreteField(
        m.Callable(
            name=m.FnName("tests.check.test_attribute_map->Eq.__eq__"),
            parameters=(m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="other", t=int_),),
            returns=bool_,
        )
    )
    # Including a class with only protocols as its bases, and a tuple
    assert concrete.concrete(r, implements).attributes.keys() == {"p", "q"} | OBJECT_KEYS
    assert (
        concrete.concrete(r, m.Tuple((int_,))).attributes.keys() == {"__len__", "__getitem__", "__iter__"} | OBJECT_KEYS
    )
    # The class object has them unbound
    ts = concrete.concrete(r, m.Type(eq)).attributes
    assert ts.keys() == OBJECT_KEYS
    assert all(field.unbound for field in ts.values())
    ts = concrete.concrete(r, m.Type(m.Tuple((int_,)))).attributes
    assert ts.keys() == {"__len__", "__getitem__", "__iter__"} | OBJECT_KEYS
    assert all(field.unbound for field in ts.values())

    # A protocol is only its members
    assert concrete.concrete(r, proto).attributes.keys() == {"p"}
    # A class that is missing from the registry has nothing, and cannot be called
    missing = m.ClassName("missing->Missing")
    assert concrete.concrete(r, missing).attributes == {}
    assert concrete.as_callable(r, m.Type(missing)) is None


def to_int(x: str) -> int: ...  # type: ignore[empty-body]


def test_function_attributes() -> None:
    r, s = helpers.registry()
    function, object_ = m.ClassName("types->FunctionType"), m.ClassName("builtins->object")
    name = runtime.assert_name_fn(runtime.convert_and_add(r, s, to_int))
    callable_ = runtime.convert_and_add(r, s, typing.Callable[[str], int])
    assert isinstance(callable_, m.Callable)

    # Without the typeshed's `FunctionType` in the registry, a function is only what it is called with
    assert concrete.concrete(r, name).attributes == {"__call__": concrete.ConcreteField(r.get(name), readonly=True)}

    # With it, a function is an instance of it, that is called with itself
    runtime.convert_and_add(r, s, types.FunctionType)
    concrete_ = concrete.concrete(r, name)
    assert concrete_.name == function
    assert concrete_.mro == [function, object_]
    assert concrete_.attributes.keys() == {"__name__", "__qualname__", "__module__", "__call__"} | OBJECT_KEYS
    assert concrete_.attributes["__name__"] == concrete.ConcreteField(m.ClassName("builtins->str"))
    assert concrete_.attributes["__call__"] == concrete.ConcreteField(r.get(name), readonly=True)
    # As is a `Callable`
    assert concrete.concrete(r, r.get(name)) == concrete_
    assert concrete.concrete(r, callable_).attributes == concrete_.attributes | {
        "__call__": concrete.ConcreteField(callable_, readonly=True)
    }


class Base:
    f: int


class Left(Base):
    f: int


class Right(Base):
    f: str  # type: ignore[assignment]


class Child(Left, Right):  # type: ignore[misc]
    pass


# def test_all_ts_again() -> None:
#     r = m.Registry()
#     s = runtime.Scope()
#     # MRO of Child(Left, Right) is Child, Left, Right, Base, object, so f is int
#     # (from Left). all_ts merges bases left to right with `|=`, and the later write
#     # wins, so Right overwrites Left and f comes back as str.
#     # The C(A, B) case above locks the same later-base-wins result in.
#     name = m.assert_name(runtime.convert_and_add(r, s, Child))
#     assert check.all_ts(r, name)["f"] == m.NameClass("builtins->int")
