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
from slypy.typeshed import builtins as typeshed_builtins, types as typeshed_types, typing as typeshed_typing

F = typing.TypeVar("F", bound=abc.Callable[..., object])
cache: abc.Callable[[F], F] = functools.cache  # type: ignore
type Function = (
    abc.Callable[..., object]
    | types.FunctionType
    | classmethod[object, typing.Any, object]
    | staticmethod[typing.Any, object]
)
TypeParam = typing.TypeVar | typing.TypeVarTuple | typing.ParamSpec
MethodTriple = (
    tuple[typing.Literal["method", "classmethod", "staticmethod", "property"], Function, None]
    | tuple[typing.Literal["property"], Function, Function]  # for setter
)


@dataclass(kw_only=True)
class Scope:
    at: m.Name | None = None
    cls: m.ClassName | m.ProtocolName | None = None
    type_var_scope: dict[TypeParam, m.TypeVar | m.TypeVarTuple | m.ParamSpec] = field(default_factory=dict)

    def copy(self) -> Scope:
        return replace(self, type_var_scope=dict(self.type_var_scope))

    def with_type_vars(self, type_vars: dict[TypeParam, m.TypeVar | m.TypeVarTuple | m.ParamSpec]) -> Scope:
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
OVERLOAD_DUMMY: object = typing._overload_dummy  # type: ignore[attr-defined] # noqa: SLF001


def convert_and_add(
    r: m.Registry,
    s: Scope,
    t: object | type[inspect._empty],
) -> m.MetaType:
    return _with_runtime_object(_convert_and_add(r, s, t), t)


def _with_runtime_object(meta: m.MetaType, runtime_object: object) -> m.MetaType:
    if not isinstance(meta, m.Base):
        return meta
    return replace(meta, position=replace(meta.position, runtime_object=runtime_object))


def _convert_and_add(
    r: m.Registry,
    s: Scope,
    t: object | type[inspect._empty],
) -> m.MetaType:
    if t is inspect._empty:  # noqa: SLF001
        return constants.UNKNOWN

    if t is None:
        t = type(None)

    if t is type:
        return m.TypeAny()

    if t is tuple:
        return m.Tuple.make((), constants.ANY)

    # A bare `Callable` is `Callable[..., Any]`
    if t is typing.Callable or t is abc.Callable:
        return m.Callable(parameters=constants.ANY_PARAMS, returns=m.Any())

    # Outside a class or function there is nowhere to attach it, so it is the one `AnyStr`
    if t is typing.AnyStr and s.at is None:
        return constants.ANY_STR

    if t is typing.Self:
        if s.cls is None:
            raise errors.SlyPyError("Self is only valid in a class")
        return m.self_typevar(s.cls)

    if isinstance(t, typing.TypeVar):
        return convert_type_var(r, s, t)

    if isinstance(t, typing.TypeVarTuple):
        raise errors.SlyPyError(f"{t} is only valid when it is unpacked, as *{t}")

    if isinstance(t, typing.ParamSpec):
        raise errors.SlyPyError(f"{t} is only valid as the parameters of a Callable, or as a type arg")

    if isinstance(t, typing.ParamSpecArgs | typing.ParamSpecKwargs):
        raise errors.SlyPyError(f"{t} is only valid as *args: P.args, **kwargs: P.kwargs")

    if _unpacked(t) is not None:
        raise NotImplementedError()  # FUTURE: `**kwargs: Unpack[TypedDict]`

    if typing.get_args(t) or getattr(t, "__args__", None) == ():
        return convert_with_args(r, s, t)

    if t in TYPING_ATOMS:
        if (meta_atom_cls := TYPING_ATOMS[t]) is not None:
            return meta_atom_cls
        raise NotImplementedError()

    if isinstance(t, type):
        t = _typeshed_overrides(t)
        name = get_name(t)
        if name not in r:
            r.add(name, name)  # for the recursive case, gets overwritten after
            if isinstance(name, m.TypedDictName):
                r.add(name, convert_typed_dict(r, Scope(), t))
            else:
                r.add(name, convert_class(r, Scope(), t))
        return name

    if isinstance(t, typing.NewType):
        name_nt = get_name(t)
        if name_nt not in r:
            r.add(name_nt, convert_new_type(r, Scope(), t))
        return name_nt

    if isinstance(t, types.FunctionType):
        if t is OVERLOAD_DUMMY:
            raise errors.SlyPyError(
                "Cannot add an overloaded function without an implementation, nothing is left of it"
            )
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


def _unpacked(t: object) -> typing.Any | None:
    if typing.get_origin(t) is typing.Unpack:
        [unpacked] = typing.get_args(t)
        return unpacked
    if isinstance(t, types.GenericAlias) and t.__unpacked__:  # `*tuple[int, ...]`
        return typing.cast(typing.Any, t.__origin__)[t.__args__]
    return None


@dataclass(frozen=True)
class Unpack:
    t: m.TypeVarTuple | m.Tuple


def from_iterable(ts: abc.Iterable[m.MetaType | Unpack]) -> m.Tuple:
    tup = m.Tuple.make(())
    for t in ts:
        if not isinstance(t, Unpack):
            tup = tup.concat(m.Tuple.make((t,)))
        elif isinstance(t.t, m.Tuple):
            tup = tup.concat(t.t)
        else:
            tup = tup.concat(m.Tuple.make((), t.t))
    return tup


def _convert_arg(r: m.Registry, s: Scope, t: object) -> m.MetaType | Unpack:
    if (unpacked := _unpacked(t)) is None:
        return _convert_and_add(r, s, t)

    if isinstance(unpacked, typing.TypeVarTuple):
        return Unpack(convert_type_var(r, s, unpacked))

    u = _convert_and_add(r, s, unpacked)
    if not isinstance(u, m.Tuple):
        raise NotImplementedError()  # FUTURE: unpack a subclass/alias of `tuple`
    return Unpack(u)


def _convert_parameters(r: m.Registry, s: Scope, t: object) -> m.Params | m.Concatenate:
    if isinstance(t, list | tuple):  # as a type arg, `typing` has `[int, str]` as a tuple
        args = from_iterable(_convert_arg(r, s, u) for u in t)
        # All of them are positional-only, so it is the same parameters however they are unpacked
        return m.Params(positional=tuple(m.Param(None, u) for u in args.prefix), args=replace(args, prefix=()))
    if t is ...:
        return constants.ANY_PARAMS
    if isinstance(t, typing.ParamSpec):
        return m.Concatenate(spec=convert_type_var(r, s, t))

    parameters = _convert_and_add(r, s, t)
    if not isinstance(parameters, m.Params | m.Concatenate):
        raise errors.SlyPyError(f"Cannot use {t} as parameters")
    return parameters


def convert_with_args(r: m.Registry, s: Scope, t: object) -> m.MetaType:
    origin, args_ = typing.get_origin(t), typing.get_args(t)
    args = list(args_)

    if origin in TYPING_GENERICS:
        if origin is tuple:
            if len(args) == 2 and args[1] == ...:
                return m.Tuple.make((), _convert_and_add(r, s, args[0]))
            return from_iterable(_convert_arg(r, s, arg) for arg in args)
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
            parameters = _convert_parameters(r, s, params)
            return m.Callable(parameters=parameters, returns=_convert_and_add(r, s, return_type))
        if origin is typing.Concatenate:
            *ts, rest = args
            parameters = _convert_parameters(r, s, rest)
            positional = tuple(m.Param(None, _convert_and_add(r, s, u)) for u in ts)
            return replace(parameters, positional=(*positional, *parameters.positional))
        if origin is typing.TypeIs:
            return m.TypeIs(_convert_and_add(r, s, args[0]))
        if origin is typing.TypeGuard:
            return m.TypeIs(_convert_and_add(r, s, args[0]))
        if origin is typing.Annotated:
            return _with_runtime_object(_convert_and_add(r, s, args[0]), t)

        raise NotImplementedError()

    u = _convert_and_add(r, s, origin)
    if not isinstance(u, m.ClassName | m.ProtocolName | m.TypedDictName):
        raise NotImplementedError()
    assert isinstance(origin, type)

    # Python fills in the type args that are left out with any defaults, strip 'em
    type_params = get_type_params(origin)
    while args and len(args) <= len(type_params) and args[-1] is type_params[len(args) - 1].__default__:
        args.pop()

    bound = from_iterable(_convert_type_arg(r, s, t) for t in args)
    return m.Specialized.make(u, bound)


def _convert_type_arg(r: m.Registry, s: Scope, t: object) -> m.MetaType | Unpack:
    # What a `ParamSpec` is specialized as: `G[[int, str]]`, `G[...]` and `G[P]`. `G[Concatenate[int, P]]` has args
    if isinstance(t, list | tuple | typing.ParamSpec) or t is ...:
        return _convert_parameters(r, s, t)
    return _convert_arg(r, s, t)


def convert_class(r: m.Registry, s: Scope, t: type[object]) -> m.Class | m.Protocol:
    assert isinstance(t, type)
    name = get_name(t)
    assert not isinstance(name, m.TypedDictName)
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
    for k, v in get_type_hints(t, include_extras=True).items():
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
                takes = fn_set.parameters
                positional = (*takes.positional, *takes.either) if isinstance(takes, m.Params) else ()
                if len(positional) != 2:
                    raise errors.SlyPyError(f"Cannot set {method_name} with {fn_set}")
                [_, parameter] = positional  # after `self`
                t_set = parameter.t

        ts.append(m.Field(k, m.Method(kind=method_kind, fn=method_name), readonly, t_set=t_set))

    if isinstance(name, m.ClassName):
        return m.Class(name, bases_plus.type_vars, bases_plus.bases, tuple(ts))
    return m.Protocol(name, bases_plus.type_vars, bases_plus.bases, tuple(ts))  # type: ignore[arg-type]


def convert_typed_dict(r: m.Registry, s: Scope, t: type[object]) -> m.TypedDict:
    name = assert_name_typed_dict(get_name(t))
    s = s.copy()
    s.at = name
    # Bind the type vars first, as the bases can refer to them
    type_vars = tuple(convert_type_var(r, s, type_var) for type_var in get_type_params(t))
    bases = list[m.TypedDictN]()
    for base in _typed_dict_bases(t):
        u = _convert_and_add(r, s, base)
        assert m.is_either(u, m.TypedDictName)
        bases.append(u)

    # `total` is only that of the fields of `t` itself, `__required_keys__` cannot see a `NotRequired` in a string
    total: bool = getattr(t, "__total__")
    hints = get_type_hints(t, include_extras=True)
    fields = tuple(_convert_dict_field(r, s, k, v, required=total) for k, v in hints.items())

    kind: typing.Literal["open", "closed"] = "closed" if getattr(t, "__closed__", None) else "open"
    extra_items = None
    # Without any it is `NoExtraItems` rather than `None`, which is a type
    extra = getattr(t, "__extra_items__", typing.NoDefault)
    if extra is not typing.NoDefault and not type(extra).__name__.endswith("NoExtraItemsType"):
        extra_items = _convert_dict_field(r, s, "__extra_items__", _eval_type(t, extra), required=False)
    return m.TypedDict(name, type_vars, tuple(bases), fields, kind, extra_items)


def _convert_dict_field(r: m.Registry, s: Scope, name: str, t: object, *, required: bool) -> m.DictField:
    runtime_object = t
    readonly = False
    while (origin := typing.get_origin(t)) in (typing.Required, typing.NotRequired, typing.ReadOnly, typing.Annotated):
        if origin is typing.ReadOnly:
            readonly = True
        elif origin is not typing.Annotated:
            required = origin is typing.Required
        t = typing.get_args(t)[0]
    field_t = _with_runtime_object(_convert_and_add(r, s, t), runtime_object)
    return m.DictField(name, field_t, required, readonly)


def convert_new_type(r: m.Registry, s: Scope, t: typing.NewType) -> m.Class:
    name = get_name(t)
    supertype = _convert_and_add(r, s, t.__supertype__)
    if not (m.is_either(supertype, m.ClassName) or isinstance(supertype, m.Tuple)):
        raise errors.SlyPyError(f"Cannot use {supertype} as the supertype of NewType {name}")

    init = m.FnName(f"{name.absolute_name}.__init__")
    parameters = m.Params(either=(m.Param("self", constants.UNKNOWN), m.Param("item", supertype)))
    r.add(init, m.Callable(name=init, parameters=parameters, returns=_convert_and_add(r, s, None)))
    return m.Class(name, (), (supertype,), (m.Field("__init__", m.Method(fn=init)),))


def convert_function(
    r: m.Registry, s: Scope, t: Function, name: m.FnName, cls: type[object] | None = None
) -> m.Callable:
    registered = typing.get_overloads(typing.cast(typing.Callable[..., object], t))
    overloads = [getattr(overload, "__func__", overload) for overload in registered]  # of a `classmethod`
    fn = _convert_signature(r, s, t, name, cls)
    if t in overloads:  # there is no implementation (see `methods`), which is the same as one that could be anything
        fn = m.Callable(name=name, parameters=constants.ANY_PARAMS, returns=constants.ANY)
    return replace(fn, overloads=tuple(_convert_signature(r, s, overload, name, cls) for overload in overloads))


def _convert_signature(
    r: m.Registry, s: Scope, t: Function, name: m.FnName, cls: type[object] | None = None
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
        if isinstance(type_param, typing.TypeVar | typing.TypeVarTuple | typing.ParamSpec):
            convert_type_var(r, s, type_param)
    sig = inspect.signature(fn)
    globals = getattr(inspect.unwrap(fn), "__globals__", {})

    def evaluate(annotation: object) -> object:
        # `inspect.signature(eval_str=True)` cannot evaluate `*args: *Ts`, so we use this
        if not isinstance(annotation, str):
            return annotation
        return eval(f"({annotation},)[0]" if annotation.startswith("*") else annotation, globals, locals)

    params = dict[inspect._ParameterKind, list[m.Param]]()  # noqa: SLF001
    args, kwargs = m.Tuple.make(), None
    specs = dict[inspect._ParameterKind, typing.ParamSpec]()  # noqa: SLF001
    for sig_name, sig_param in sig.parameters.items():
        annotation = evaluate(sig_param.annotation)
        if sig_param.kind is inspect.Parameter.VAR_POSITIONAL and isinstance(annotation, typing.ParamSpecArgs):
            specs[sig_param.kind] = annotation.__origin__
        elif sig_param.kind is inspect.Parameter.VAR_KEYWORD and isinstance(annotation, typing.ParamSpecKwargs):
            specs[sig_param.kind] = annotation.__origin__
        elif sig_param.kind is inspect.Parameter.VAR_POSITIONAL:
            u = _convert_arg(r, s, annotation)
            args = from_iterable((u,)) if isinstance(u, Unpack) else m.Tuple.make((), u)
        elif sig_param.kind is inspect.Parameter.VAR_KEYWORD:
            kwargs = _convert_and_add(r, s, annotation)
        else:
            t_param = _convert_and_add(r, s, annotation)
            has_default = sig_param.default is not inspect._empty  # noqa: SLF001
            params.setdefault(sig_param.kind, []).append(m.Param(sig_name, t_param, has_default))
    positional = tuple(params.get(inspect.Parameter.POSITIONAL_ONLY, ()))
    either = tuple(params.get(inspect.Parameter.POSITIONAL_OR_KEYWORD, ()))
    keyword = tuple(params.get(inspect.Parameter.KEYWORD_ONLY, ()))
    parameters: m.Params | m.Concatenate
    if specs:
        spec = specs.get(inspect.Parameter.VAR_POSITIONAL)
        if spec is None or spec is not specs.get(inspect.Parameter.VAR_KEYWORD) or keyword:
            raise errors.SlyPyError(f"{name} has to take both of *args: P.args, **kwargs: P.kwargs, and no keywords")
        # Those before `P` can only be passed positionally, as whatever `P` is could take the same name as a keyword
        parameters = m.Concatenate(positional=(*positional, *either), spec=convert_type_var(r, s, spec))
    else:
        parameters = m.Params(positional=positional, either=either, args=args, keyword=keyword, kwargs=kwargs)
    returns = _convert_and_add(r, s, evaluate(sig.return_annotation))
    type_vars = tuple(type_var for type_var in s.type_var_scope.values() if type_var.at == name)
    return m.Callable(name=name, type_vars=type_vars, parameters=parameters, returns=returns)


@dataclass
class Bases[T]:
    bases: tuple[T, ...]  # including bound TypeVars
    type_vars: tuple[m.TypeVar | m.TypeVarTuple | m.ParamSpec, ...]


def _is_typed_dict(t: object) -> bool:
    # Along with those of `typing_extensions`, which until 3.15 is the only way to make a closed one
    return typing.is_typeddict(t) or type(t).__name__ == "_TypedDictMeta"


def _typed_dict_bases(t: type[object]) -> list[object]:
    # The rest are `TypedDict` itself, and `Generic`
    return [base for base in types.get_original_bases(t) if _is_typed_dict(typing.get_origin(base) or base)]


def _is_protocol(t: type[object]) -> bool:
    for u in types.get_original_bases(t):
        v = typing.get_origin(u) or u
        if v is typing.Protocol:
            return True
    return False


@typing.overload
def get_bases(
    r: m.Registry, s: Scope, t: type[object], kind: typing.Literal["class"]
) -> Bases[m.ClassN | m.ProtocolN | m.Tuple]: ...
@typing.overload
def get_bases(r: m.Registry, s: Scope, t: type[object], kind: typing.Literal["protocol"]) -> Bases[m.ProtocolN]: ...
def get_bases(
    r: m.Registry, s: Scope, t: type[object], kind: typing.Literal["class", "protocol"]
) -> Bases[m.ClassN | m.ProtocolN | m.Tuple] | Bases[m.ProtocolN]:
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
        if not any(m.is_either(base, m.ClassName) or isinstance(base, m.Tuple) for base in bases):
            bases = (*bases, object_)

    # TODO: raise something better
    if kind == "class":
        if not all(m.is_either(base, m.ClassName | m.ProtocolName) or isinstance(base, m.Tuple) for base in bases):
            raise NotImplementedError()
    if kind == "protocol":
        if not all(m.is_either(base, m.ProtocolName) for base in bases):
            raise NotImplementedError()
    return Bases(bases, type_vars)  # type: ignore[return-value]


def get_type_params(t: type[object]) -> tuple[TypeParam, ...]:
    type_params = list[TypeParam]()
    for u in types.get_original_bases(t):
        v = typing.get_origin(u) or u
        if v is typing.Protocol or v is typing.Generic:
            type_params.extend(_unpacked(arg) or arg for arg in typing.get_args(u))  # it is `Generic[*Ts]`
    return tuple(type_params)


@typing.overload
def convert_type_var(r: m.Registry, s: Scope, t: typing.TypeVar) -> m.TypeVar: ...
@typing.overload
def convert_type_var(r: m.Registry, s: Scope, t: typing.TypeVarTuple) -> m.TypeVarTuple: ...
@typing.overload
def convert_type_var(r: m.Registry, s: Scope, t: typing.ParamSpec) -> m.ParamSpec: ...
def convert_type_var(r: m.Registry, s: Scope, t: TypeParam) -> m.TypeVar | m.TypeVarTuple | m.ParamSpec:
    if t in s.type_var_scope:
        return s.type_var_scope[t]
    if s.at is None:
        raise errors.SlyPyError("No name to attach TypeVar to")

    if isinstance(t, typing.TypeVarTuple):
        s.type_var_scope[t] = m.TypeVarTuple(
            name=t.__name__,
            index=sum((u.name, u.at) == (t.__name__, s.at) for u in s.type_var_scope.values()),
            at=s.at,
            default=from_iterable([_convert_arg(r, s, t.__default__)]) if t.has_default() else None,
        )
        return s.type_var_scope[t]

    if isinstance(t, typing.ParamSpec):
        s.type_var_scope[t] = m.ParamSpec(
            name=t.__name__,
            index=sum((u.name, u.at) == (t.__name__, s.at) for u in s.type_var_scope.values()),
            at=s.at,
            default=_convert_parameters(r, s, t.__default__) if t.has_default() else None,
        )
        return s.type_var_scope[t]

    bound: m.MetaType | tuple[m.MetaType, ...] = constants.OBJECT
    if t.__bound__ is not None:
        bound = _convert_and_add(r, s, t.__bound__)
    if t.__constraints__:
        bound = tuple(_convert_and_add(r, s, constraint) for constraint in t.__constraints__)

    variance = m.Variance.INVARIANT
    if t.__covariant__:
        variance = m.Variance.COVARIANT
    elif t.__contravariant__:
        variance = m.Variance.CONTRAVARIANT
    elif t.__infer_variance__:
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


TYPESHED_PREFIX = typeshed.__package__ + "."


def assert_name_class(t: m.MetaType) -> m.ClassName:
    if not isinstance(t, m.ClassName):
        raise errors.SlyPyError(f"{t} is not a NameClass")
    return t


def assert_name_protocol(t: m.MetaType) -> m.ProtocolName:
    if not isinstance(t, m.ProtocolName):
        raise errors.SlyPyError(f"{t} is not a NameProtocol")
    return t


def assert_name_typed_dict(t: m.MetaType) -> m.TypedDictName:
    if not isinstance(t, m.TypedDictName):
        raise errors.SlyPyError(f"{t} is not a NameTypedDict")
    return t


def assert_name_fn(t: m.MetaType) -> m.FnName:
    if not isinstance(t, m.FnName):
        raise errors.SlyPyError(f"{t} is not a NameFn")
    return t


@typing.overload
def get_name(t: type) -> m.ClassName | m.ProtocolName | m.TypedDictName: ...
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
        if _is_typed_dict(t):
            return m.TypedDictName(f"{module}->{t.__name__}")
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
        if getattr(v, "__func__", v) is OVERLOAD_DUMMY:  # in the case of protocols
            key = types.SimpleNamespace(__module__=t.__module__, __qualname__=f"{t.__qualname__}.{k}")
            if overloads := typing.get_overloads(key):  # type: ignore[arg-type]
                v = type(v)(overloads[0]) if isinstance(v, classmethod | staticmethod) else overloads[0]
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
def get_type_hints(obj: type[object], *, include_extras: bool = False) -> dict[str, object]:
    annotations: dict[str, object] = obj.__dict__.get("__annotations__", {})
    for base in _typed_dict_bases(obj):
        # The annotations of a `TypedDict` include those of its bases, which are not its own unless it overrides them
        inherited = getattr(typing.get_origin(base) or base, "__annotations__")
        annotations = {k: v for k, v in annotations.items() if k not in inherited or inherited[k] != v}
    hints = {name: _eval_type(obj, value) for name, value in annotations.items()}
    if include_extras:
        return hints
    return {k: typing._strip_annotations(t) for k, t in hints.items()}  # type: ignore # noqa: SLF001


def _eval_type(obj: type[object], value: object) -> object:
    base_locals = getattr(sys.modules.get(obj.__module__, None), "__dict__", {})
    base_globals = dict(vars(obj))
    if value is None:
        value = type(None)
    if isinstance(value, str):
        value = typing.ForwardRef(value, is_argument=False, is_class=True)
    return typing._eval_type(value, base_globals, base_locals, obj.__type_params__)  # type: ignore # noqa: SLF001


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
    if t is abc.Mapping:
        return typeshed_typing.Mapping
    return t
