from __future__ import annotations

from collections import abc
from dataclasses import dataclass, field, replace
import enum
import functools
import inspect
import sys
import types
import typing
from slypy import errors, metatypes as m
from slypy import typeshed
from slypy import constants
from slypy.typeshed import builtins as typeshed_builtins, types as typeshed_types

F = typing.TypeVar("F", bound=abc.Callable[..., object])
cache: abc.Callable[[F], F] = functools.cache  # type: ignore
type Function = (
    abc.Callable[..., object]
    | types.FunctionType
    | classmethod[object, typing.Any, object]
    | staticmethod[typing.Any, object]
)
MethodTriple = (
    tuple[typing.Literal["method", "classmethod", "staticmethod", "property"], Function, None]
    | tuple[typing.Literal["property"], Function, Function]  # for setter
)


@dataclass(kw_only=True)
class Scope:
    at: m.Name | None = None
    cls: m.ClassName | m.ProtocolName | None = None
    type_var_scope: dict[typing.TypeVar, m.TypeVar] = field(default_factory=dict)

    def copy(self) -> Scope:
        return replace(self, type_var_scope=dict(self.type_var_scope))

    def with_type_vars(self, type_vars: dict[typing.TypeVar, m.TypeVar]) -> Scope:
        return replace(self, type_var_scope=self.type_var_scope | type_vars)


TYPING_ATOMS = {
    typing.Any: constants.ANY,
    typing.NoReturn: constants.NO_RETURN,
    typing.Never: constants.NEVER,
    typing.LiteralString: constants.LITERAL_STRING,
    typing.TypeAlias: None,
    typing.ParamSpecArgs: None,
    typing.ParamSpecKwargs: None,
    typing.TypeAliasType: None,
    typing.NamedTuple: None,
    typing.TypedDict: None,
    typing.Protocol: None,
}
TYPING_GENERICS = (
    tuple,
    type,
    abc.Callable,
    typing.Union,
    types.UnionType,
    typing.Optional,
    typing.Concatenate,
    typing.Literal,
    typing.ClassVar,
    typing.Final,
    typing.Required,  # Used in TypedDict
    typing.NotRequired,  # Used in TypedDict
    typing.ReadOnly,  # Used in TypedDict
    typing.Annotated,
    typing.TypeIs,
    typing.TypeGuard,
    typing.Unpack,
    typing.Generic,
    typing.Protocol,
)
TYPING_CONSTRUCTORS = (
    typing.TypeVar,
    typing.TypeVarTuple,
    typing.ParamSpec,
    typing.NewType,
)
TYPING_DECORATORS = (
    typing.dataclass_transform,
    typing.overload,
    typing.final,
    typing.no_type_check,
    typing.override,
)


# We temporarily have a name pointing to itself for the recursive case
class RegistryRecursive(typing.Protocol):
    refs: dict[m.Name | m.TypeAlias, m.Class | m.Protocol | m.MetaType]

    def get(self, n: m.Name | m.TypeAlias) -> m.Class | m.Protocol | m.MetaType: ...
    def __contains__(self, n: m.Name | m.TypeAlias) -> bool: ...
    def add(self, name: m.Name | m.TypeAlias, t: m.Class | m.Protocol | m.MetaType | m.Name | m.TypeAlias) -> None: ...


def convert_and_add(
    r: m.Registry,
    s: Scope,
    t: object | type[inspect._empty],
) -> m.MetaType:
    return _convert_and_add(typing.cast(RegistryRecursive, r), s, t)


def _convert_and_add(
    r: RegistryRecursive,
    s: Scope,
    t: object | type[inspect._empty],
) -> m.MetaType:
    if t is inspect._empty:
        return constants.UNKNOWN

    if t is None:
        t = type(None)

    if t is type:
        return m.TypeAny()

    if t is tuple:
        return m.Tuple(constants.ANY)

    # A bare `Callable` is `Callable[..., Any]`
    if t is typing.Callable or t is abc.Callable:
        return m.Callable(parameters=m.AnyParameters(), returns=m.Any())

    # Outside a class or function there is nowhere to attach it, so it is the one `AnyStr`
    if t is typing.AnyStr and s.at is None:
        return constants.ANY_STR

    if t is typing.Self:
        if s.cls is None:
            raise errors.SlyPyError("Self is only valid in a class")
        return m.self_typevar(s.cls)

    if isinstance(t, typing.TypeVar):
        return convert_type_var(r, s, t)

    if typing.get_args(t):
        return convert_with_args(r, s, t)

    if t in TYPING_ATOMS:
        if (meta_atom_cls := TYPING_ATOMS[t]) is not None:
            return meta_atom_cls
        raise NotImplementedError()

    if isinstance(t, type):
        t = _typeshed_overrides(t)
        name = get_name(t)
        if name not in r:
            r.refs[name] = name  # for the recursive case, gets overwritten after
            meta_cls = convert_class(r, Scope(), t)
            r.add(name, meta_cls)
        return name

    if isinstance(t, typing.NewType):
        name_nt = get_name(t)
        if name_nt not in r:
            r.add(name_nt, convert_new_type(r, Scope(), t))
        return name_nt

    if isinstance(t, types.FunctionType):
        name_fn = get_name(t)
        if name_fn not in r:
            meta_fn = convert_function(r, Scope(), t, name_fn)
            r.add(name_fn, meta_fn)
        return name_fn

    if isinstance(t, typing.TypeAliasType):
        name_ta = get_name(t)
        if name_ta not in r:
            r.add(name_ta, name_ta)
            meta_ta = _convert_and_add(r, Scope(), t.__value__)
            r.add(name_ta, meta_ta)
        return name_ta

    raise errors.SlyPyError(f"Cannot add type {t}")


def convert_with_args(r: RegistryRecursive, s: Scope, t: object) -> m.MetaType:
    origin, args = typing.get_origin(t), typing.get_args(t)

    if origin in TYPING_GENERICS:
        if origin is tuple:
            if len(args) == 2 and args[1] == ...:
                return m.Tuple(_convert_and_add(r, s, args[0]))
            return m.Tuple(tuple(_convert_and_add(r, s, arg) for arg in args))
        if origin is type:
            if len(args) != 1:
                raise errors.SlyPyError("Too many args for type()")
            if args[0] is type:
                raise NotImplementedError()  # FUTURE: `type[type]`, the class object of a metaclass
            return m.Type.make(_convert_and_add(r, s, args[0]))
        if origin is typing.Literal:
            literals = list[m.Literal]()
            for arg in args:
                if not isinstance(arg, m.LiteralValueBefore):
                    raise errors.SlyPyError(f"Cannot use {arg} as Literal value")
                if isinstance(arg, enum.Enum):
                    arg = m.EnumValue(assert_name_class(_convert_and_add(r, s, arg.__class__)), arg.name, arg.value)
                literals.append(m.Literal.make(arg))
            return m.Union.make(*literals)
        if origin is typing.Union or origin is types.UnionType:
            return m.Union.make(*(_convert_and_add(r, s, arg) for arg in args))
        if origin is abc.Callable:
            [params, return_type] = args
            parameters = (
                tuple(
                    m.Parameter(kind=m.ParameterKind.POSITIONAL_ONLY, name=None, t=_convert_and_add(r, s, param))
                    for param in params
                )
                if isinstance(params, list)
                else m.AnyParameters()
            )
            return m.Callable(parameters=parameters, returns=_convert_and_add(r, s, return_type))
        if origin is typing.TypeIs:
            return m.TypeIs(_convert_and_add(r, s, args[0]))
        if origin is typing.TypeGuard:
            return m.TypeIs(_convert_and_add(r, s, args[0]))

        raise NotImplementedError()

    u = _convert_and_add(r, s, origin)
    if not isinstance(u, m.ClassName | m.ProtocolName):
        raise NotImplementedError()

    # Python fills in the type args that are left out with the defaults of their type vars, as they are. They are left
    # out again here, as a default can mention the type vars before it (see `specialize.with_defaults`)
    assert isinstance(origin, type)
    type_params = get_type_params(origin)
    while args and len(args) <= len(type_params) and args[-1] is type_params[len(args) - 1].__default__:
        args = args[:-1]

    bound = tuple(_convert_and_add(r, s, arg) for arg in args)
    if isinstance(u, m.ClassName):
        return m.ClassSpecialized(u, bound)
    return m.ProtocolSpecialized(u, bound)


def convert_class(r: RegistryRecursive, s: Scope, t: type[object]) -> m.Class | m.Protocol:
    assert isinstance(t, type)
    name = get_name(t)
    kind: typing.Literal["class", "protocol"]
    if isinstance(name, m.ClassName):
        kind = "class"
    else:
        kind = "protocol"

    s_bases = s.copy()
    s_bases.at = name
    s_bases.cls = name
    bases_plus = get_bases(r, s_bases, t, kind)
    s = s_bases.with_type_vars(dict(zip(get_type_params(t), bases_plus.type_vars, strict=True)))

    ts = list[m.Field]()
    for k, v in get_type_hints(t).items():
        if typing.get_origin(v) is typing.ClassVar:
            [u] = typing.get_args(v)
            ts.append(m.Field(k, _convert_and_add(r, s, u), class_var=True))
        else:
            ts.append(m.Field(k, _convert_and_add(r, s, v)))
    if issubclass(t, enum.Enum):
        for member in t:
            value = m.EnumValue(assert_name_class(name), member.name, member.value)
            ts.append(m.Field(member.name, m.Literal.make(value), readonly=True, class_var=True))
    for k, [method_kind, method, setter] in methods(t).items():
        readonly = False
        t_set = None
        method_name = m.FnName(f"{name.absolute_name}.{k}")
        fn = convert_function(r, s, method, method_name, t)
        r.add(method_name, fn)
        if method_kind == "property":
            if setter is None:
                readonly = True
            else:
                fn_set = convert_function(r, s, setter, method_name, t)
                assert isinstance(fn_set.parameters, tuple)
                [_, parameter] = fn_set.parameters  # after `self`
                t_set = parameter.t

        ts.append(m.Field(k, m.Method(kind=method_kind, fn=method_name), readonly, t_set=t_set))

    if isinstance(name, m.ClassName):
        return m.Class(name, bases_plus.type_vars, bases_plus.bases, tuple(ts))
    return m.Protocol(name, bases_plus.type_vars, bases_plus.bases, tuple(ts))  # type: ignore[arg-type]


def convert_new_type(r: RegistryRecursive, s: Scope, t: typing.NewType) -> m.Class:
    name = get_name(t)
    supertype = _convert_and_add(r, s, t.__supertype__)
    if not isinstance(supertype, m.ClassName | m.ClassSpecialized | m.Tuple):
        raise errors.SlyPyError(f"Cannot use {supertype} as the supertype of NewType {name}")

    init = m.FnName(f"{name.absolute_name}.__init__")
    parameters = (
        m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="self", t=constants.UNKNOWN),
        m.Parameter(kind=m.ParameterKind.POSITIONAL_OR_KEYWORD, name="item", t=supertype),
    )
    r.add(init, m.Callable(name=init, parameters=parameters, returns=_convert_and_add(r, s, None)))
    return m.Class(name, (), (supertype,), (m.Field("__init__", m.Method(fn=init)),))


def convert_function(
    r: RegistryRecursive, s: Scope, t: Function, name: m.FnName, cls: type[object] | None = None
) -> m.Callable:
    s = s.copy()
    s.at = name
    fn = typing.cast(typing.Callable[..., object], t)
    # Because of `from __future__ import annotations`
    fn_type_params = getattr(inspect.unwrap(fn), "__type_params__", ())
    type_params = (*getattr(cls, "__type_params__", ()), *fn_type_params)
    locals = {type_param.__name__: type_param for type_param in type_params}
    # Bind in declaration order, `def f[T, U](u: U, t: T)` is specialized as `f[T, U]`
    for type_param in fn_type_params:
        if isinstance(type_param, typing.TypeVar):
            convert_type_var(r, s, type_param)
    sig = inspect.signature(fn, eval_str=True, locals=locals)
    parameters = list[m.Parameter]()
    for sig_name, sig_param in sig.parameters.items():
        parameter = m.Parameter(
            kind=PARAMETER_KIND_MAP[sig_param.kind],
            name=sig_name,
            t=_convert_and_add(r, s, sig_param.annotation),
            has_default=sig_param.default is not inspect._empty,
        )
        parameters.append(parameter)
    returns = _convert_and_add(r, s, sig.return_annotation)
    type_vars = tuple(type_var for type_var in s.type_var_scope.values() if type_var.at == name)
    return m.Callable(name=name, type_vars=type_vars, parameters=tuple(parameters), returns=returns)


@dataclass
class Bases[T]:
    bases: tuple[T, ...]  # including bound TypeVars
    type_vars: tuple[m.TypeVar, ...]


def _is_protocol(t: type[object]) -> bool:
    for u in types.get_original_bases(t):
        v = typing.get_origin(u) or u
        if v is typing.Protocol:
            return True
    return False


@typing.overload
def get_bases(
    r: RegistryRecursive, s: Scope, t: type[object], kind: typing.Literal["class"]
) -> Bases[m.ClassOrProtocolN | m.Tuple]: ...
@typing.overload
def get_bases(
    r: RegistryRecursive, s: Scope, t: type[object], kind: typing.Literal["protocol"]
) -> Bases[m.ProtocolN]: ...
def get_bases(
    r: RegistryRecursive, s: Scope, t: type[object], kind: typing.Literal["class", "protocol"]
) -> Bases[m.ClassOrProtocolN | m.Tuple] | Bases[m.ProtocolN]:
    raw_bases = list[type[object]]()
    for u in types.get_original_bases(t):
        v = typing.get_origin(u) or u
        if v is not typing.Protocol and v is not typing.Generic and v is not object:
            raw_bases.append(u)

    # Bind the type vars first, as the bases (and later type vars' bounds) can refer to them
    s = s.copy()
    type_vars = tuple(convert_type_var(r, s, type_var) for type_var in get_type_params(t))

    bases = tuple(_convert_and_add(r, s, base) for base in raw_bases)
    # Every class but `object` ends in it, including one with only protocols as its bases
    if kind == "class" and get_name(t) != constants.OBJECT:
        object_ = _convert_and_add(r, s, object)
        if not any(isinstance(base, m.ClassName | m.ClassSpecialized | m.Tuple) for base in bases):
            bases = (*bases, object_)

    # TODO: raise something better
    if kind == "class":
        if not all(isinstance(base, m.ClassOrProtocolN | m.Tuple) for base in bases):
            raise NotImplementedError()
    if kind == "protocol":
        if not all(isinstance(base, m.ProtocolN) for base in bases):
            raise NotImplementedError()
    return Bases(bases, type_vars)  # type: ignore[return-value]


def get_type_params(t: type[object]) -> tuple[typing.TypeVar, ...]:
    type_params = list[typing.TypeVar]()
    for u in types.get_original_bases(t):
        v = typing.get_origin(u) or u
        if v is typing.Protocol or v is typing.Generic:
            type_params.extend(typing.get_args(u))
    return tuple(type_params)


def convert_type_var(r: RegistryRecursive, s: Scope, t: typing.TypeVar) -> m.TypeVar:
    if t in s.type_var_scope:
        return s.type_var_scope[t]
    if s.at is None:
        raise errors.SlyPyError("No name to attach TypeVar to")

    bound: m.MetaType | tuple[m.MetaType, ...] = constants.OBJECT
    if t.__bound__ is not None:
        bound = _convert_and_add(r, s, t.__bound__)
    if t.__constraints__:
        bound = tuple(_convert_and_add(r, s, constraint) for constraint in t.__constraints__)

    variance = m.Variance.INVARIANT  # what `TypeVar("T")` is
    if t.__covariant__:
        variance = m.Variance.COVARIANT
    elif t.__contravariant__:
        variance = m.Variance.CONTRAVARIANT
    elif t.__infer_variance__:  # what the `T` of `class X[T]` is
        variance = m.Variance.INFER_VARIANCE

    index = sum((u.name, u.at) == (t.__name__, s.at) for u in s.type_var_scope.values())
    if s.cls is not None and t is typing.Self and s.at == s.cls:  # type: ignore[comparison-overlap]
        index += 1
    s.type_var_scope[t] = m.TypeVar(
        name=t.__name__,
        index=index,
        at=s.at,
        bound=bound,
        variance=variance,
        default=_convert_and_add(r, s, t.__default__) if t.has_default() else None,
    )
    return s.type_var_scope[t]


PARAMETER_KIND_MAP = {
    inspect.Parameter.POSITIONAL_ONLY: m.ParameterKind.POSITIONAL_ONLY,
    inspect.Parameter.POSITIONAL_OR_KEYWORD: m.ParameterKind.POSITIONAL_OR_KEYWORD,
    inspect.Parameter.VAR_POSITIONAL: m.ParameterKind.VAR_POSITIONAL,
    inspect.Parameter.KEYWORD_ONLY: m.ParameterKind.KEYWORD_ONLY,
    inspect.Parameter.VAR_KEYWORD: m.ParameterKind.VAR_KEYWORD,
}

TYPESHED_PREFIX = typeshed.__package__ + "."


def assert_name_class(t: m.MetaType) -> m.ClassName:
    if not isinstance(t, m.ClassName):
        raise errors.SlyPyError(f"{t} is not a NameClass")
    return t


def assert_name_protocol(t: m.MetaType) -> m.ProtocolName:
    if not isinstance(t, m.ProtocolName):
        raise errors.SlyPyError(f"{t} is not a NameProtocol")
    return t


def assert_name_fn(t: m.MetaType) -> m.FnName:
    if not isinstance(t, m.FnName):
        raise errors.SlyPyError(f"{t} is not a NameFn")
    return t


@typing.overload
def get_name(t: type) -> m.ClassName | m.ProtocolName: ...
@typing.overload
def get_name(t: types.FunctionType) -> m.FnName: ...
@typing.overload
def get_name(t: typing.TypeAliasType) -> m.TypeAlias: ...
@typing.overload
def get_name(t: typing.NewType) -> m.ClassName: ...
@cache
def get_name(t: type | types.FunctionType | typing.TypeAliasType | typing.NewType) -> m.Name | m.TypeAlias:
    module = t.__module__
    assert isinstance(module, str)
    if module.startswith(TYPESHED_PREFIX):
        module = module[len(TYPESHED_PREFIX) :]
    if isinstance(t, type):
        if _is_protocol(t):
            return m.ProtocolName(f"{module}->{t.__name__}")
        return m.ClassName(f"{module}->{t.__name__}")
    if isinstance(t, typing.NewType):
        return m.ClassName(f"{module}->{t.__name__}")  # type: ignore[attr-defined]
    if isinstance(t, types.FunctionType):
        return m.FnName(f"{module}->{t.__name__}")
    if isinstance(t, typing.TypeAliasType):
        return m.TypeAlias(f"{module}->{t.__name__}")
    raise NotImplementedError()


@cache
def methods(t: type[object]) -> dict[str, MethodTriple]:
    out = dict[str, MethodTriple]()
    for k, v in t.__dict__.items():
        pair: MethodTriple
        if isinstance(v, classmethod):
            v = v.__func__
            pair = "classmethod", v, None
        elif isinstance(v, staticmethod) and inspect.isfunction(v.__func__):
            v = v.__func__
            pair = "staticmethod", v, None
        elif isinstance(v, property):
            assert v.fget is not None
            if v.fset is None:
                pair = "property", v.fget, None
            else:
                pair = "property", v.fget, v.fset
            v = v.fget
        elif inspect.isfunction(v):
            pair = "method", v, None
        else:
            continue

        # Only add methods defined directly on class
        if not getattr(v, "__qualname__", "").startswith(f"{t.__name__}."):
            continue

        out[k] = pair

    return out


# Trimmed typing.get_type_hints() that doesn't traverse MRO
def get_type_hints(obj: type[object]) -> dict[str, object]:
    hints = dict[str, type[object]]()
    base_locals = getattr(sys.modules.get(obj.__module__, None), "__dict__", {})
    base_globals = dict(vars(obj))
    for name, value in obj.__dict__.get("__annotations__", {}).items():
        if value is None:
            value = type(None)
        if isinstance(value, str):
            value = typing.ForwardRef(value, is_argument=False, is_class=True)
        value = typing._eval_type(value, base_globals, base_locals, obj.__type_params__)  # type: ignore
        hints[name] = value
    return {k: typing._strip_annotations(t) for k, t in hints.items()}  # type: ignore


def _typeshed_overrides(t: type[object]) -> type[object]:
    if t is types.FunctionType:
        t = typeshed_types.FunctionType
    if t is bool:
        return typeshed_builtins.bool
    if t is object:
        return typeshed_builtins.object
    if t is int:
        return typeshed_builtins.int
    if t is str:
        return typeshed_builtins.str
    if t is types.NoneType:
        return typeshed_builtins.NoneType
    if t is list:
        return typeshed_builtins.list
    if t is set:
        return typeshed_builtins.set
    return t
