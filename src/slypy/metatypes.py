from __future__ import annotations

from dataclasses import KW_ONLY, dataclass, field, replace
import enum
import typing
from slypy import errors, helpers


@dataclass
class Registry:
    refs: dict[Name | TypeAlias, Class | Protocol | MetaType] = field(default_factory=dict)

    @typing.overload
    def get(self, n: ClassName) -> Class: ...
    @typing.overload
    def get(self, n: ProtocolName) -> Protocol: ...
    @typing.overload
    def get(self, n: FnName) -> Callable: ...
    @typing.overload
    def get(self, n: TypeAlias) -> MetaType: ...
    def get(self, n: Name | TypeAlias) -> Class | Protocol | MetaType:
        from slypy import constants

        if n not in self:
            return constants.registry_missing(typing.cast(typing.Hashable, type(n)))
        return self.refs[n]

    def __contains__(self, n: Name | TypeAlias) -> bool:
        return n in self.refs

    def add(self, name: Name | TypeAlias, t: Class | Protocol | MetaType) -> None:
        self.refs[name] = t


@dataclass(frozen=True)
class _Base:
    _: KW_ONLY
    position: helpers.Position | None = field(default=None, repr=False, hash=False, compare=False)

    def with_position(self, other: _Base) -> typing.Self:
        return replace(self, position=other.position)


@dataclass(frozen=True)
class Union(_Base):
    ts: frozenset[MetaType]

    @classmethod
    def make(cls, *args: MetaType, position: helpers.Position | None = None) -> MetaType:
        from slypy.canonicalize import make_union

        return make_union(args, position)

    def __repr__(self) -> str:
        return "(" + " | ".join(repr(t) for t in self.ts) + ")"


@dataclass(frozen=True)
class Intersection(_Base):
    ts: frozenset[MetaType]  # `make()` of nothing is `object`

    @classmethod
    def make(cls, *args: MetaType, position: helpers.Position | None = None) -> MetaType:
        from slypy.canonicalize import make_intersection

        return make_intersection(args, position)

    def __repr__(self) -> str:
        return "(" + " & ".join(repr(t) for t in self.ts) + ")"


@dataclass(frozen=True)
class Not(_Base):
    t: MetaType

    @classmethod
    def make(cls, t: MetaType, *, position: helpers.Position | None = None) -> MetaType:
        from slypy.canonicalize import make_not

        return make_not(t, position)

    def __repr__(self) -> str:
        return f"~{self.t!r}"


@dataclass(frozen=True)
class Tuple(_Base):
    ts: tuple[MetaType, ...] | MetaType

    def __repr__(self) -> str:
        if isinstance(self.ts, tuple):
            return f"tuple[{', '.join(repr(t) for t in self.ts) or '()'}]"
        return f"tuple[{self.ts!r}, ...]"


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
class Literal(_Base):
    value: LiteralValue
    t: MetaType

    @classmethod
    def make(cls, value: LiteralValue, position: helpers.Position | None = None) -> typing.Self:
        return cls(
            value=value,
            t=replace(literal_to_type_name(value), position=position),
            position=position,
        )

    def __repr__(self) -> str:
        return f"Literal[{self.value!r}]"


@dataclass(frozen=True)
class Error(_Base):
    message: str

    def __repr__(self) -> str:
        return f"Error[{self.message}]"


class ParameterKind(helpers.Enum):
    POSITIONAL_ONLY = 1
    POSITIONAL_OR_KEYWORD = 2
    VAR_POSITIONAL = 3  # corresponds to *args
    KEYWORD_ONLY = 4  # those which appear after * or *args
    VAR_KEYWORD = 5  # corresponds to **kwargs


# see `inspect.signature`
@dataclass(frozen=True, kw_only=True)
class Parameter(_Base):
    kind: ParameterKind
    name: str | None
    t: MetaType
    has_default: bool = False

    def __repr__(self) -> str:
        t = repr(self.t)
        if self.kind is ParameterKind.VAR_POSITIONAL:
            t = f"*{t}"
        if self.kind is ParameterKind.VAR_KEYWORD:
            t = f"**{t}"
        name = ""
        if self.name is not None:
            name = f"{self.name}: "
        return f"{name}{t}"


@dataclass(frozen=True)
class AnyParameters:
    def __repr__(self) -> str:
        return "..."


@dataclass(frozen=True, kw_only=True)
class Callable(_Base):
    name: FnName | None = None
    type_vars: tuple[TypeVar, ...] = ()
    parameters: tuple[Parameter, ...] | AnyParameters
    returns: MetaType

    def __repr__(self) -> str:
        if isinstance(self.parameters, AnyParameters):
            return f"Callable[{self.parameters!r}, {repr(self.returns)}]"
        parameters = ", ".join(repr(p) for p in self.parameters)
        if self.name is None:
            return f"Callable[[{parameters}], {repr(self.returns)}]"
        return f"def {self.name.value}({parameters}) -> {repr(self.returns)}"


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
class TypeVar(_Base):
    name: str
    index: int  # for eg: `Generic[a.T, b.T]`
    at: Name
    # We set to `object` for `typing.TypeVar(bound=None)`
    # and `tuple(...)` for `typing.TypeVar(constraints=...)`
    bound: MetaType | tuple[MetaType, ...]  # see also `Type.t`
    variance: Variance
    default: MetaType | None = None  # can mention the type vars before it, eg: `class X[T, U = list[T]]`

    def __repr__(self) -> str:
        return f"{self.name}{"'" * self.index}@{self.at!r}"


@dataclass(frozen=True)
class ClassSpecialized(_Base):
    """Eg: list[int]"""

    t: ClassName
    bound: tuple[MetaType, ...]

    def __repr__(self) -> str:
        return f"{self.t!r}[{', '.join(repr(b) for b in self.bound)}]"


@dataclass(frozen=True)
class ProtocolSpecialized(_Base):
    """Eg: list[int]"""

    t: ProtocolName
    bound: tuple[MetaType, ...]

    def __repr__(self) -> str:
        return f"{self.t!r}[{', '.join(repr(b) for b in self.bound)}]"


@dataclass(frozen=True)
class FnSpecialized(_Base):
    """Eg: f[int]"""

    t: FnName
    bound: tuple[MetaType, ...]

    def __repr__(self) -> str:
        return f"{self.t!r}[{', '.join(repr(b) for b in self.bound)}]"


@dataclass(frozen=True)
class Type(_Base):
    t: MetaTypeAllowedInType

    @typing.overload
    @classmethod
    def make(cls, t: MetaTypeAllowedInType, *, position: helpers.Position | None = None) -> Type: ...
    @typing.overload
    @classmethod
    def make(cls, t: Any, *, position: helpers.Position | None = None) -> TypeAny: ...
    @typing.overload
    @classmethod
    def make(cls, t: Unknown | Error, *, position: helpers.Position | None = None) -> Unknown | Error: ...
    @typing.overload
    @classmethod
    def make(cls, t: MetaType, *, position: helpers.Position | None = None) -> MetaType: ...
    @classmethod
    def make(cls, t: MetaType, *, position: helpers.Position | None = None) -> MetaType:
        from slypy.canonicalize import make_type

        return make_type(t, position)

    def __repr__(self) -> str:
        return f"type[{self.t!r}]"


@dataclass(frozen=True, kw_only=True)
class Method(_Base):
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
class Class(_Base):
    name: ClassName | ClassSpecialized
    type_vars: tuple[TypeVar, ...]
    bases: tuple[ClassOrProtocolN | Tuple, ...]
    fields: tuple[Field, ...]

    @property
    def origin(self) -> ClassName:
        if isinstance(self.name, ClassSpecialized):
            return self.name.t
        return self.name

    def __repr__(self) -> str:
        return repr(self.name)


@dataclass(frozen=True)
class Protocol(_Base):
    name: ProtocolName | ProtocolSpecialized
    type_vars: tuple[TypeVar, ...]
    bases: tuple[ProtocolN, ...]
    fields: tuple[Field, ...]

    @property
    def origin(self) -> ProtocolName:
        if isinstance(self.name, ProtocolSpecialized):
            return self.name.t
        return self.name

    def __repr__(self) -> str:
        return f"{repr(self.name)}(Protocol)"


@dataclass(frozen=True)
class _Name(_Base):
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
class FnName(_Name): ...


Named = Class | Protocol | Callable
Name = ClassName | ProtocolName | FnName


@dataclass(frozen=True, repr=False)
class TypeAlias(_Name): ...


ClassOrProtocolN = ClassName | ProtocolName | ClassSpecialized | ProtocolSpecialized
ProtocolN = ProtocolName | ProtocolSpecialized
# What `Type.t` can be - `type[Any]` is its own `TypeAny`
MetaTypeAllowedInType = (
    ClassOrProtocolN  #
    | TypeVar
    | Tuple
    | Callable
    | TypeAlias
    # | Union | Intersection | Not  # canonicalize to Union[Type]
)


@dataclass(frozen=True)
class Unknown(_Base):
    def __repr__(self) -> str:
        return "Unknown"


@dataclass(frozen=True)
class Any(_Base):
    def __repr__(self) -> str:
        return "Any"


@dataclass(frozen=True)
class TypeAny(_Base):
    def __repr__(self) -> str:
        return "type[Any]"


# extended types, used at typechecktime


@dataclass(frozen=True)
class GetAttr(_Base):
    t: MetaType
    attr: str

    def __repr__(self) -> str:
        return f"{self.t!r}.{self.attr}"


@dataclass(frozen=True)
class LiteralString(_Base):
    def __repr__(self) -> str:
        return "LiteralString"


@dataclass(frozen=True)
class NoReturn(_Base):
    def __repr__(self) -> str:
        return "NoReturn"


@dataclass(frozen=True)
class TypeIs(_Base):
    t: MetaType

    def __repr__(self) -> str:
        return f"TypeIs[{self.t}]"


@dataclass(frozen=True)
class TypeGuard(_Base):
    t: MetaType

    def __repr__(self) -> str:
        return f"TypeGuard[{self.t}]"


MetaTypeNoFnName = (
    ClassName  #
    | ProtocolName
    | ClassSpecialized
    | ProtocolSpecialized
    | Literal
    | Tuple
    | Callable
    | TypeVar
    | Type
    | TypeAny
    | TypeAlias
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
MetaType = MetaTypeNoFnName | FnName | FnSpecialized

if typing.TYPE_CHECKING:
    _: _Base = typing.cast(MetaType, None)


def self_typevar(cls: ClassOrProtocolN) -> TypeVar:
    at = cls.t if isinstance(cls, ClassSpecialized | ProtocolSpecialized) else cls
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
        for b in self.because:
            out += "\n".join("  " + line for line in repr(b).splitlines())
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
        return ClassName("builtins->bytes")
    if isinstance(value, str):
        return ClassName("builtins->str")
    if value is None:
        return constants.NONE_TYPE
    if isinstance(value, EnumValue):
        return value.t
    typing.assert_never(value)


def walk[T: MetaType | Named | Method | Field](pre: T, f: typing.Callable[[MetaType | Named], MetaType | Named]) -> T:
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
        return t.__class__(
            ts=tuple(walk(u, f) for u in t.ts) if isinstance(t.ts, tuple) else walk(t.ts, f),
            position=t.position,
        )
    elif isinstance(t, Callable):
        return t.__class__(
            name=t.name,
            parameters=t.parameters
            if isinstance(t.parameters, AnyParameters)
            else tuple(
                Parameter(
                    kind=p.kind,
                    name=p.name,
                    t=walk(p.t, f),
                    has_default=p.has_default,
                    position=p.position,
                )
                for p in t.parameters
            ),
            returns=walk(t.returns, f),
            type_vars=tuple(walk(v, f) for v in t.type_vars),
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
    elif isinstance(t, ClassSpecialized):
        return t.__class__(
            t=walk(t.t, f),
            bound=tuple(walk(b, f) for b in t.bound),
            position=t.position,
        )
    elif isinstance(t, ProtocolSpecialized):
        return t.__class__(
            t=walk(t.t, f),
            bound=tuple(walk(b, f) for b in t.bound),
            position=t.position,
        )
    elif isinstance(t, FnSpecialized):
        return t.__class__(
            t=walk(t.t, f),
            bound=tuple(walk(b, f) for b in t.bound),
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
    raise RuntimeError("Missing walk handler")


def walk_field(field: Field, f: typing.Callable[[MetaType | Named], MetaType | Named]) -> Field:
    return replace(
        field,
        t=walk(field.t, f),
        t_set=None if field.t_set is None else walk(field.t_set, f),
    )
