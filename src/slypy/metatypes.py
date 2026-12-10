from __future__ import annotations

from dataclasses import KW_ONLY, dataclass, field, replace
import enum
from functools import cached_property
import typing
from slypy import errors, helpers

if typing.TYPE_CHECKING:
    from typing_extensions import TypeForm


@dataclass
class Pending:
    result: NotIsSubType | None


@dataclass
class Cached:
    result: NotIsSubType | None


@dataclass
class Early:
    result: NotIsSubType | None


class Solver:
    def add(self, a: MetaType, b: MetaType) -> None:
        return None

    def return_early(self, r: Registry, a: MetaType, b: MetaType) -> Early | None:
        return None

    def rollback_on_not_is_subtype(self, f: typing.Callable[[], NotIsSubType | None]) -> NotIsSubType | None:
        return f()


NULL_SOLVER = Solver()
TSolver = typing.TypeVar("TSolver", bound=Solver, default=Solver, covariant=True)


@dataclass
class Registry(typing.Generic[TSolver]):
    _refs: dict[Name | TypeAlias, Class | Protocol | TypedDict | MetaType] = field(default_factory=dict)

    @typing.overload
    def get(self, n: ClassName) -> Class: ...
    @typing.overload
    def get(self, n: ProtocolName) -> Protocol: ...
    @typing.overload
    def get(self, n: TypedDictName) -> TypedDict: ...
    @typing.overload
    def get(self, n: FnName) -> Callable: ...
    @typing.overload
    def get(self, n: TypeAlias) -> MetaType: ...
    def get(self, n: Name | TypeAlias) -> Class | Protocol | TypedDict | MetaType:
        from slypy import constants

        if n not in self:
            return constants.registry_missing(n)
        return self._refs[n]

    def __contains__(self, n: Name | TypeAlias) -> bool:
        return n in self._refs

    def add(self, name: Name | TypeAlias, t: Class | Protocol | TypedDict | MetaType) -> None:
        self._refs[name] = t

    # For now a very basic cache
    _cache: dict[tuple[MetaType, MetaType], NotIsSubType | Pending | None] = field(default_factory=dict)
    _original_cache: dict[tuple[MetaType, MetaType], NotIsSubType | Pending | None] = field(default_factory=dict)

    def cache_get(self, a: MetaType, b: MetaType) -> Pending | Cached | None:
        if (a, b) in self._cache:
            cached = self._cache[(a, b)]
            if isinstance(cached, Pending):
                return cached
            if self.solver is NULL_SOLVER:
                return Cached(cached)
        return None

    def cache_set(self, a: MetaType, b: MetaType, result: NotIsSubType | Pending | None) -> None:
        self._cache[(a, b)] = result

    solver: TSolver = NULL_SOLVER  # type: ignore[misc,assignment]

    def with_solver[USolver: Solver](self, solver: USolver) -> Registry[USolver]:
        if self.solver is NULL_SOLVER:
            self._original_cache = self._cache
            return replace(self, _cache={}, solver=solver)  # type: ignore[return-value,arg-type]
        return replace(self, solver=solver)  # type: ignore[return-value,arg-type]

    def original(self) -> Registry[Solver]:
        return replace(self, _cache=self._original_cache, solver=NULL_SOLVER)  # type: ignore[arg-type]


@dataclass(frozen=True)
class Base:
    _: KW_ONLY
    position: helpers.Position = field(
        default_factory=lambda: helpers.NO_POSITION, repr=False, hash=False, compare=False
    )

    def with_position(self, other: Base) -> typing.Self:
        return replace(self, position=other.position)


class Variance(enum.Enum):
    INFER_VARIANCE = "INFER_VARIANCE"
    INVARIANT = "INVARIANT"
    COVARIANT = "COVARIANT"
    CONTRAVARIANT = "CONTRAVARIANT"


VarianceInferred = typing.Literal[
    Variance.INVARIANT,
    Variance.COVARIANT,
    Variance.CONTRAVARIANT,
]


@dataclass(frozen=True)
class TypeVar(Base):
    name: str
    index: int  # for eg: `Generic[a.T, b.T]`
    at: Name
    # We set to `object` for `typing.TypeVar(bound=None)`
    # and `tuple(...)` for `typing.TypeVar(constraints=...)`
    bound: MetaType | tuple[MetaType, ...]  # see also `Type.t`
    variance: Variance
    default: MetaType | None = None

    def __repr__(self) -> str:
        return f"{self.name}{"'" * self.index}@{self.at!r}"

    @cached_property
    def as_many(self) -> frozenset[typing.Self] | None:
        if isinstance(self.bound, tuple):
            return frozenset(replace(self, bound=constraint) for constraint in self.bound)
        return None


@dataclass(frozen=True)
class TypeVarTuple(Base):
    name: str
    index: int
    at: Name
    default: Tuple | None = None

    def __repr__(self) -> str:
        return f"{self.name}{"'" * self.index}@{self.at!r}"


@dataclass(frozen=True)
class ParamSpec(Base):
    name: str
    index: int
    at: Name
    default: Params | Concatenate | None = None

    def __repr__(self) -> str:
        return f"{self.name}{"'" * self.index}@{self.at!r}"


@dataclass(frozen=True)
class Union(Base):
    ts: frozenset[MetaType]

    @classmethod
    def make(cls, *args: MetaType, position: helpers.Position = helpers.NO_POSITION) -> MetaType:
        from slypy.canonicalize import make_union

        return make_union(args, position)

    def __repr__(self) -> str:
        return "(" + " | ".join(repr(t) for t in self.ts) + ")"


@dataclass(frozen=True)
class Intersection(Base):
    ts: frozenset[MetaType]  # `make()` of nothing is `object`

    @classmethod
    def make(cls, *args: MetaType, position: helpers.Position = helpers.NO_POSITION) -> MetaType:
        from slypy.canonicalize import make_intersection

        return make_intersection(args, position)

    def __repr__(self) -> str:
        return "(" + " & ".join(repr(t) for t in self.ts) + ")"


@dataclass(frozen=True)
class Not(Base):
    t: MetaType

    @classmethod
    def make(cls, t: MetaType, *, position: helpers.Position = helpers.NO_POSITION) -> MetaType:
        from slypy.canonicalize import make_not

        return make_not(t, position)

    def __repr__(self) -> str:
        return f"~{self.t!r}"


@dataclass(frozen=True)
class Tuple(Base):
    prefix: tuple[MetaType, ...] = ()
    many: MetaType | TypeVarTuple | None = None
    suffix: tuple[MetaType, ...] = ()

    @classmethod
    def make(
        cls,
        prefix: tuple[MetaType, ...] = (),
        many: MetaType | TypeVarTuple | None = None,
        suffix: tuple[MetaType, ...] = (),
        *,
        position: helpers.Position = helpers.NO_POSITION,
    ) -> typing.Self:
        if many is None:
            return cls((*prefix, *suffix), position=position)
        return cls(prefix, many, suffix, position=position)

    @cached_property
    def each(self) -> MetaType | None:
        if self.prefix or self.suffix or isinstance(self.many, TypeVarTuple):
            return None
        return self.many

    @cached_property
    def ts(self) -> tuple[MetaType, ...]:
        many = () if isinstance(self.many, TypeVarTuple | None) else (self.many,)
        return (*self.prefix, *many, *self.suffix)

    def concat(self, other: Tuple) -> Tuple:
        if self.many is None:
            return Tuple.make((*self.prefix, *other.prefix), other.many, other.suffix)
        if other.many is None:
            return Tuple(self.prefix, self.many, (*self.suffix, *other.prefix))
        raise errors.SlyPyError(f"More than one unpack of any length in {self!r}, {other!r}")

    def items_repr(self) -> str:
        many = list[str]()
        if isinstance(self.many, TypeVarTuple):
            many = [f"*{self.many!r}"]
        elif self.many is not None:
            many = [f"*tuple[{self.many!r}, ...]"]
        return ", ".join([*map(repr, self.prefix), *many, *map(repr, self.suffix)]) or "()"

    def __repr__(self) -> str:
        if self.each is not None:
            return f"tuple[{self.each!r}, ...]"
        return f"tuple[{self.items_repr()}]"


@dataclass(frozen=True)
class EnumValue:
    t: ClassName
    name: str
    value: str | int

    def __repr__(self) -> str:
        return f"{self.t!r}.{self.name}"


LiteralValueBefore = bool | int | float | bytes | str | enum.Enum | None
LiteralValue = bool | int | float | bytes | str | EnumValue | None


@dataclass(frozen=True)
class Literal(Base):
    value: LiteralValue
    t: MetaType

    @classmethod
    def make(cls, value: LiteralValue, position: helpers.Position = helpers.NO_POSITION) -> typing.Self:
        return cls(
            value=value,
            t=replace(literal_to_type_name(value), position=position),
            position=position,
        )

    def __repr__(self) -> str:
        return f"Literal[{self.value!r}]"


@dataclass(frozen=True)
class Error(Base):
    message: str

    def __repr__(self) -> str:
        return f"Error[{self.message}]"


@dataclass(frozen=True)
class Param(Base):
    name: str | None
    t: MetaType
    has_default: bool = False

    def __repr__(self) -> str:
        return repr(self.t) if self.name is None else f"{self.name}: {self.t!r}"


@dataclass(frozen=True, kw_only=True)
class Params(Base):
    positional: tuple[Param, ...] = ()
    either: tuple[Param, ...] = ()
    args: Tuple = Tuple.make()
    keyword: tuple[Param, ...] = ()
    kwargs: MetaType | None = None

    def items_repr(self) -> str:
        args = list[str]()
        if self.args.each is not None:
            args = [f"*{self.args.each!r}"]
        elif self.args != Tuple.make():
            args = [f"*({self.args.items_repr()})"]
        kwargs = [] if self.kwargs is None else [f"**{self.kwargs!r}"]
        return ", ".join(
            [*map(repr, self.positional), *map(repr, self.either), *args, *map(repr, self.keyword), *kwargs]
        )

    def __repr__(self) -> str:
        if isinstance(self.args.each, Any) and isinstance(self.kwargs, Any) and not self.either and not self.keyword:
            if not self.positional:
                return "..."
            if all(p.name is None for p in self.positional):
                return f"Concatenate[{', '.join(repr(p.t) for p in self.positional)}, ...]"
        return f"[{self.items_repr()}]"


@dataclass(frozen=True, kw_only=True)
class Concatenate(Base):
    positional: tuple[Param, ...] = ()
    spec: ParamSpec

    def items_repr(self) -> str:
        return ", ".join([*map(repr, self.positional), f"*{self.spec!r}.args", f"**{self.spec!r}.kwargs"])

    def __repr__(self) -> str:
        if not self.positional:
            return repr(self.spec)
        if all(p.name is None for p in self.positional):
            return f"Concatenate[{', '.join(repr(p.t) for p in self.positional)}, {self.spec!r}]"
        return f"[{self.items_repr()}]"


@dataclass(frozen=True, kw_only=True)
class Callable(Base):
    name: FnName | None = None
    type_vars: tuple[TypeVar | TypeVarTuple | ParamSpec, ...] = ()
    parameters: Params | Concatenate
    returns: MetaType
    overloads: tuple[Callable, ...] = ()

    def __repr__(self) -> str:
        if self.overloads:
            return f"Overload[{', '.join(map(repr, self.overloads))}]"
        if self.name is not None:
            return f"def {self.name.value}({self.parameters.items_repr()}) -> {self.returns!r}"
        return f"Callable[{self.parameters!r}, {self.returns!r}]"


TName = typing.TypeVar(
    "TName",
    bound="ClassName | ProtocolName | TypedDictName | FnName",
    default="ClassName | ProtocolName | TypedDictName | FnName",
    covariant=True,
)


@dataclass(frozen=True)
class Specialized(Base, typing.Generic[TName]):
    """Eg: list[int], f[int]"""

    t: TName  # type: ignore[misc]
    bound: Tuple

    def __repr__(self) -> str:
        return f"{self.t!r}[{self.bound.items_repr()}]"

    # fmt: off
    @classmethod
    @typing.overload
    def make(cls, t: ClassName, bound: Tuple, position: helpers.Position = helpers.NO_POSITION) -> Specialized[ClassName]: ...
    @classmethod
    @typing.overload
    def make(cls, t: ProtocolName, bound: Tuple, position: helpers.Position = helpers.NO_POSITION) -> Specialized[ProtocolName]: ...
    @classmethod
    @typing.overload
    def make(cls, t: TypedDictName, bound: Tuple, position: helpers.Position = helpers.NO_POSITION) -> Specialized[TypedDictName]: ...
    @classmethod
    @typing.overload
    def make(cls, t: FnName, bound: Tuple, position: helpers.Position = helpers.NO_POSITION) -> Specialized[FnName]: ...
    @classmethod
    def make(cls, t: Name, bound: Tuple, position: helpers.Position = helpers.NO_POSITION) -> Specialized[Name]:
        return Specialized(t, bound, position=position)
    # fmt: on


def is_specialized[T: ClassName | ProtocolName | TypedDictName | FnName](
    t: object,
    u: type[T],
) -> typing.TypeIs[Specialized[T]]:
    return isinstance(t, Specialized) and isinstance(t.t, u)


def is_either[T: ClassName | ProtocolName | TypedDictName | FnName](
    t: object,
    u: TypeForm[T],
) -> typing.TypeIs[T | Specialized[T]]:
    return isinstance(t, u) or is_specialized(t, u)  # type: ignore[arg-type]


@dataclass(frozen=True)
class Type(Base):
    t: ClassN | ProtocolN | TypedDictN | TypeVar | Tuple | Callable | TypeAlias

    # fmt: off
    @typing.overload
    @classmethod
    def make(cls, t: ClassN | ProtocolN | TypedDictN | TypeVar | Tuple | Callable | TypeAlias, *, position: helpers.Position = helpers.NO_POSITION) -> Type: ...
    @typing.overload
    @classmethod
    def make(cls, t: Any, *, position: helpers.Position = helpers.NO_POSITION) -> TypeAny: ...
    @typing.overload
    @classmethod
    def make(cls, t: Unknown | Error, *, position: helpers.Position = helpers.NO_POSITION) -> Unknown | Error: ...
    @typing.overload
    @classmethod
    def make(cls, t: MetaType, *, position: helpers.Position = helpers.NO_POSITION) -> MetaType: ...
    @classmethod
    def make(cls, t: MetaType, *, position: helpers.Position = helpers.NO_POSITION) -> MetaType:
        # fmt: on
        from slypy.canonicalize import make_type

        return make_type(t, position)

    def __repr__(self) -> str:
        return f"type[{self.t!r}]"


@dataclass(frozen=True, kw_only=True)
class Method(Base):
    kind: typing.Literal["method", "classmethod", "staticmethod", "property"] = "method"
    fn: FnName

    def __repr__(self) -> str:
        return repr(self.fn)


@dataclass(frozen=True)
class Field:
    name: str
    t: MetaType | Method
    readonly: bool = False
    class_var: bool = False
    t_set: MetaType | None = None  # for `@property.setter`

    def __repr__(self) -> str:
        t = repr(self.t)
        if self.readonly:
            t = f"ReadOnly[{t}]"
        if self.class_var:
            t = f"ClassVar[{t}]"
        if self.t_set is not None:
            t = f"{t} (set: {self.t_set!r})"
        return f"{self.name}: {t}"


@dataclass(frozen=True)
class Class(Base):
    name: ClassName | Specialized[ClassName]
    type_vars: tuple[TypeVar | TypeVarTuple | ParamSpec, ...]
    bases: tuple[ClassN | ProtocolN | Tuple, ...]
    fields: tuple[Field, ...]

    @property
    def origin(self) -> ClassName:
        if isinstance(self.name, Specialized):
            return self.name.t
        return self.name

    def __repr__(self) -> str:
        return repr(self.name)


@dataclass(frozen=True)
class Protocol(Base):
    name: ProtocolName | Specialized[ProtocolName]
    type_vars: tuple[TypeVar | TypeVarTuple | ParamSpec, ...]
    bases: tuple[ProtocolN, ...]
    fields: tuple[Field, ...]

    @property
    def origin(self) -> ProtocolName:
        if isinstance(self.name, Specialized):
            return self.name.t
        return self.name

    def __repr__(self) -> str:
        return f"{repr(self.name)}(Protocol)"


@dataclass(frozen=True)
class DictField:
    name: str
    t: MetaType
    required: bool = True
    readonly: bool = False

    def __repr__(self) -> str:
        t = repr(self.t)
        if self.readonly:
            t = f"ReadOnly[{t}]"
        if not self.required:
            t = f"NotRequired[{t}]"
        return f"{self.name}: {t}"


@dataclass(frozen=True)
class TypedDict(Base):
    name: TypedDictName | Specialized[TypedDictName]
    type_vars: tuple[TypeVar | TypeVarTuple | ParamSpec, ...]
    bases: tuple[TypedDictN, ...]
    fields: tuple[DictField, ...]
    kind: typing.Literal["open", "closed"] = "open"
    extra_items: DictField | None = None

    @property
    def origin(self) -> TypedDictName:
        if isinstance(self.name, Specialized):
            return self.name.t
        return self.name

    def __repr__(self) -> str:
        return f"{repr(self.name)}(TypedDict)"


@dataclass(frozen=True)
class _Name(Base):
    absolute_name: str

    def __repr__(self) -> str:
        return self.absolute_name

    @property
    def module(self) -> str:
        return self.absolute_name.partition("->")[0]

    @property
    def value(self) -> str:
        return self.absolute_name.partition("->")[2] or "<no-name>"


@dataclass(frozen=True, repr=False)
class ClassName(_Name): ...


@dataclass(frozen=True, repr=False)
class ProtocolName(_Name): ...


@dataclass(frozen=True, repr=False)
class TypedDictName(_Name): ...


@dataclass(frozen=True, repr=False)
class FnName(_Name): ...


ClassN = ClassName | Specialized[ClassName]
ProtocolN = ProtocolName | Specialized[ProtocolName]
TypedDictN = TypedDictName | Specialized[TypedDictName]
FnN = FnName | Specialized[FnName]
Named = Class | Protocol | TypedDict | Callable
Name = ClassName | ProtocolName | TypedDictName | FnName


@dataclass(frozen=True, repr=False)
class TypeAlias(_Name): ...


@dataclass(frozen=True)
class Unknown(Base):
    def __repr__(self) -> str:
        return "Unknown"


@dataclass(frozen=True)
class Any(Base):
    def __repr__(self) -> str:
        return "Any"


@dataclass(frozen=True)
class TypeAny(Base):
    def __repr__(self) -> str:
        return "type[Any]"


# extended types, used at typechecktime


@dataclass(frozen=True)
class GetAttr(Base):
    t: MetaType
    attr: str

    def __repr__(self) -> str:
        return f"{self.t!r}.{self.attr}"


@dataclass(frozen=True)
class LiteralString(Base):
    def __repr__(self) -> str:
        return "LiteralString"


@dataclass(frozen=True)
class NoReturn(Base):
    def __repr__(self) -> str:
        return "NoReturn"


@dataclass(frozen=True)
class TypeIs(Base):
    t: MetaType

    def __repr__(self) -> str:
        return f"TypeIs[{self.t}]"


@dataclass(frozen=True)
class TypeGuard(Base):
    t: MetaType

    def __repr__(self) -> str:
        return f"TypeGuard[{self.t}]"


MetaTypeNoFnName = (
    ClassName  #
    | ProtocolName
    | TypedDictName
    | Specialized[ClassName]
    | Specialized[ProtocolName]
    | Specialized[TypedDictName]
    | Literal
    | Tuple
    | Callable
    | TypeVar
    | Type
    | TypeAny
    | TypeAlias
    | Params
    | Concatenate
    | Union
    | Intersection
    | Not
    | Unknown
    | Any
    | Error
    # extended types
    | GetAttr
    | LiteralString
    | NoReturn
    | TypeIs
    | TypeGuard
)
MetaType = MetaTypeNoFnName | FnName | Specialized[FnName]

if typing.TYPE_CHECKING:
    _: Base = typing.cast(MetaType, None)


def self_typevar(cls: ClassN | ProtocolN) -> TypeVar:
    at = cls.t if isinstance(cls, Specialized) else cls
    return TypeVar(name="Self", index=0, at=at, bound=cls, variance=Variance.INVARIANT)


@dataclass
class NotIsSubType:
    a: MetaType | Named
    b: MetaType | Named
    message: str
    because: list[NotIsSubType] = field(default_factory=list)

    def __repr__(self) -> str:
        out = self.message.format(a=self.a, b=self.b)
        if self.because:
            out += " because:\n"
        out += "\n".join("\n".join("  " + line for line in repr(b).splitlines()) for b in self.because)
        return out


@dataclass(repr=False)
class NotIsSubTypeError(NotIsSubType): ...


def python_to_meta(t: type[object]) -> ClassName:
    if isinstance(t, type):
        return ClassName(f"{t.__module__}->{t.__name__}")
    raise errors.SlyPyError(f"Unhandled type: {t}")


def literal_to_type_name(value: LiteralValue) -> ClassName:
    from slypy import constants

    if isinstance(value, bool):
        return constants.BOOL
    if isinstance(value, int):
        return constants.INT
    if isinstance(value, float):
        return constants.FLOAT
    if isinstance(value, bytes):
        return constants.BYTES
    if isinstance(value, str):
        return constants.STR
    if value is None:
        return constants.NONE_TYPE
    if isinstance(value, EnumValue):
        return value.t
    typing.assert_never(value)


def swap[T: MetaType](t: T, old: MetaType | frozenset[MetaType], new: MetaType) -> T:
    if not isinstance(old, frozenset):
        old = frozenset((old,))
    return walk(t, lambda u: new if u in old else u)


def walk[T: MetaType | Named | Method | Field | DictField | TypeVarTuple | ParamSpec](
    pre: T,
    # A `TypeVarTuple` is swapped for the `Tuple` of what it is, and a `ParamSpec` for the parameters
    f: typing.Callable[[MetaType | Named | TypeVarTuple | ParamSpec], MetaType | Named | TypeVarTuple | ParamSpec],
) -> T:
    if isinstance(pre, Method):
        return pre
    if isinstance(pre, Field):
        return pre.__class__(
            name=pre.name,
            t=walk(pre.t, f),
            readonly=pre.readonly,
            class_var=pre.class_var,
            t_set=None if pre.t_set is None else walk(pre.t_set, f),
        )
    if isinstance(pre, DictField):
        return pre.__class__(
            name=pre.name,
            t=walk(pre.t, f),
            required=pre.required,
            readonly=pre.readonly,
        )
    t: T = f(pre)  # type: ignore[assignment,arg-type]
    if t is not pre:
        return t  # if `f()` actually did something, continue
    if isinstance(t, Unknown | Any | TypeAny | Name | TypeAlias | Error):
        return t
    elif isinstance(t, Type):
        return t.__class__(
            t=walk(t.t, f),
            position=t.position,
        )
    elif isinstance(t, GetAttr):
        return t.__class__(
            t=walk(t.t, f),
            attr=t.attr,
            position=t.position,
        )
    elif isinstance(t, Params):
        return _walk_params(t, f)  # type: ignore[return-value]
    elif isinstance(t, Concatenate):
        return _walk_concatenate(t, f)  # type: ignore[return-value]
    elif isinstance(t, Not):
        return t.__class__(
            t=walk(t.t, f),
            position=t.position,
        )
    elif isinstance(t, Literal):
        return t.__class__(
            value=t.value,
            t=t.t,
            position=t.position,
        )
    elif isinstance(t, Union | Intersection):
        return t.__class__(  # type: ignore[return-value]
            ts=frozenset(walk(u, f) for u in t.ts),
            position=t.position,
        )
    elif isinstance(t, Tuple):
        return replace(_walk_tuple(t, f), position=t.position)  # type: ignore[return-value]
    elif isinstance(t, Callable):
        return t.__class__(
            name=t.name,
            parameters=walk(t.parameters, f),
            returns=walk(t.returns, f),
            type_vars=tuple(walk(v, f) for v in t.type_vars),
            overloads=tuple(walk(overload, f) for overload in t.overloads),
            position=t.position,
        )
    elif isinstance(t, TypeVar):
        return t.__class__(
            name=t.name,
            index=t.index,
            at=t.at,
            bound=tuple(walk(b, f) for b in t.bound) if isinstance(t.bound, tuple) else walk(t.bound, f),
            position=t.position,
            variance=t.variance,
            default=None if t.default is None else walk(t.default, f),
        )
    elif isinstance(t, TypeVarTuple):
        return t.__class__(
            name=t.name,
            index=t.index,
            at=t.at,
            default=None if t.default is None else walk(t.default, f),
            position=t.position,
        )
    elif isinstance(t, ParamSpec):
        return t.__class__(
            name=t.name,
            index=t.index,
            at=t.at,
            default=None if t.default is None else walk(t.default, f),
            position=t.position,
        )
    elif isinstance(t, Specialized):
        return t.__class__(  # type: ignore[return-value]
            t=walk(t.t, f),  # type: ignore[arg-type]
            bound=_walk_tuple(t.bound, f),
            position=t.position,
        )
    elif isinstance(t, Class | Protocol):
        return t.__class__(  # type: ignore[return-value]
            name=t.name,  # type: ignore[arg-type]
            bases=tuple(walk(b, f) for b in t.bases),  # type: ignore[misc]
            fields=tuple(walk(field, f) for field in t.fields),
            type_vars=tuple(walk(v, f) for v in t.type_vars),
            position=t.position,
        )
    elif isinstance(t, TypedDict):
        return t.__class__(
            name=t.name,
            type_vars=tuple(walk(v, f) for v in t.type_vars),
            bases=tuple(walk(b, f) for b in t.bases),
            fields=tuple(walk(field, f) for field in t.fields),
            kind=t.kind,
            extra_items=None if t.extra_items is None else walk(t.extra_items, f),
            position=t.position,
        )
    raise RuntimeError("Missing walk handler")


@typing.overload
def walk_fn(fn: Callable, f: typing.Callable[[Callable], Callable]) -> Callable: ...
@typing.overload
def walk_fn(fn: Callable, f: typing.Callable[[Callable], Callable | None]) -> Callable | None: ...
def walk_fn(fn: Callable, f: typing.Callable[[Callable], Callable | None]) -> Callable | None:
    implementation = f(replace(fn, overloads=()))
    overloads = tuple(o for o in (f(o) for o in fn.overloads) if o is not None)
    if implementation is None or (fn.overloads and not overloads):
        return None
    return replace(implementation, overloads=overloads)


def _walk_tuple(
    tup: Tuple,
    f: typing.Callable[[MetaType | Named | TypeVarTuple | ParamSpec], MetaType | Named | TypeVarTuple | ParamSpec],
) -> Tuple:
    prefix, suffix = (
        Tuple.make(tuple(walk(u, f) for u in tup.prefix)),
        Tuple.make(tuple(walk(u, f) for u in tup.suffix)),
    )
    if tup.many is None:
        return prefix.concat(suffix)
    many = walk(tup.many, f)
    if isinstance(tup.many, TypeVarTuple) and isinstance(many, Tuple):  # what it was swapped for, in its place
        return prefix.concat(many).concat(suffix)
    return prefix.concat(Tuple.make((), many)).concat(suffix)


def _walk_params(
    params: Params,
    f: typing.Callable[[MetaType | Named | TypeVarTuple | ParamSpec], MetaType | Named | TypeVarTuple | ParamSpec],
) -> Params:
    def walk_all(ps: tuple[Param, ...]) -> tuple[Param, ...]:
        return tuple(replace(p, t=walk(p.t, f)) for p in ps)

    return Params(
        positional=walk_all(params.positional),
        either=walk_all(params.either),
        args=_walk_tuple(params.args, f),
        keyword=walk_all(params.keyword),
        kwargs=None if params.kwargs is None else walk(params.kwargs, f),
        position=params.position,
    )


def _walk_concatenate(
    params: Concatenate,
    f: typing.Callable[[MetaType | Named | TypeVarTuple | ParamSpec], MetaType | Named | TypeVarTuple | ParamSpec],
) -> Params | Concatenate:
    positional = tuple(replace(p, t=walk(p.t, f)) for p in params.positional)
    spec = walk(params.spec, f)
    if isinstance(spec, ParamSpec):
        return Concatenate(positional=positional, spec=spec, position=params.position)
    if not isinstance(spec, Params | Concatenate):
        raise errors.SlyPyError(f"Cannot use {spec!r} as parameters")
    # What it was swapped for, after those before it
    return replace(spec, positional=(*positional, *spec.positional), position=params.position)
