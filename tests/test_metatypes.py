import dataclasses

from slypy import metatypes as m

import pytest

Int = m.ClassName("builtins->int")
Str = m.ClassName("builtins->str")
Color = m.ClassName("colors->Color")
Proto = m.ProtocolName("protos->Proto")
Movie = m.TypedDictName("movies->Movie")
Ts = m.TypeVarTuple(name="Ts", index=0, at=m.ClassName("a->C"))
Ps = m.ParamSpec(name="Ps", index=0, at=m.ClassName("a->C"))
ANY_PARAMS = m.Params(args=m.Tuple.make((), m.Any()), kwargs=m.Any())


@pytest.mark.parametrize(
    "t, expected",
    [
        (m.Unknown(), "Unknown"),
        (m.Any(), "Any"),
        (m.Tuple.make(()), "tuple[()]"),
        (m.Tuple.make((Int, Str)), "tuple[builtins->int, builtins->str]"),
        (m.Tuple.make((), Int), "tuple[builtins->int, ...]"),
        (Ts, "Ts@a->C"),
        (m.Tuple.make((Int,), Ts), "tuple[builtins->int, *Ts@a->C]"),
        (m.Tuple.make((), Ts), "tuple[*Ts@a->C]"),
        (m.Tuple.make((), Int, (Str,)), "tuple[*tuple[builtins->int, ...], builtins->str]"),
        (m.Tuple.make((Str,), Int, (Str,)), "tuple[builtins->str, *tuple[builtins->int, ...], builtins->str]"),
        (m.Specialized(Color, m.Tuple.make((Int,), Ts)), "colors->Color[builtins->int, *Ts@a->C]"),
        (m.Specialized(Color, m.Tuple.make((), Int)), "colors->Color[*tuple[builtins->int, ...]]"),
        (m.Specialized(Color, m.Tuple.make()), "colors->Color[()]"),
        (m.Callable(parameters=ANY_PARAMS, returns=Str), "Callable[..., builtins->str]"),
        (
            m.Callable(
                parameters=dataclasses.replace(ANY_PARAMS, positional=(m.Param(None, Int), m.Param(None, Str))),
                returns=Str,
            ),
            "Callable[Concatenate[builtins->int, builtins->str, ...], builtins->str]",
        ),
        (
            m.Callable(
                name=m.FnName("a->f"),
                parameters=m.Params(
                    positional=(m.Param("a", Int),),
                    either=(m.Param("b", Str),),
                    args=m.Tuple.make((), Int),
                    keyword=(m.Param("c", Str),),
                    kwargs=Int,
                ),
                returns=Str,
            ),
            "def f(a: builtins->int, b: builtins->str, *builtins->int, c: builtins->str, **builtins->int)"
            " -> builtins->str",
        ),
        # `*args` that is an unpack, rather than each of the `args` being the same type
        (
            m.Callable(parameters=m.Params(args=m.Tuple.make((), Ts)), returns=Int),
            "Callable[[*(*Ts@a->C)], builtins->int]",
        ),
        # A `ParamSpec`, and the parameters that end with whatever it is
        (Ps, "Ps@a->C"),
        (m.ParamSpec(name="Ps", index=1, at=m.FnName("a->f")), "Ps'@a->f"),
        (m.Concatenate(spec=Ps), "Ps@a->C"),
        (m.Concatenate(positional=(m.Param(None, Int),), spec=Ps), "Concatenate[builtins->int, Ps@a->C]"),
        (m.Callable(parameters=m.Concatenate(spec=Ps), returns=Str), "Callable[Ps@a->C, builtins->str]"),
        (
            m.Callable(parameters=m.Concatenate(positional=(m.Param(None, Int),), spec=Ps), returns=Str),
            "Callable[Concatenate[builtins->int, Ps@a->C], builtins->str]",
        ),
        (
            m.Callable(
                name=m.FnName("a->f"), parameters=m.Concatenate(positional=(m.Param("x", Int),), spec=Ps), returns=Str
            ),
            "def f(x: builtins->int, *Ps@a->C.args, **Ps@a->C.kwargs) -> builtins->str",
        ),
        # An overloaded function is each of its overloads, without the implementation that is behind them
        (
            m.Callable(
                name=m.FnName("a->f"),
                parameters=ANY_PARAMS,
                returns=m.Any(),
                overloads=(
                    m.Callable(name=m.FnName("a->f"), parameters=m.Params(either=(m.Param("x", Int),)), returns=Int),
                    m.Callable(name=m.FnName("a->f"), parameters=m.Params(either=(m.Param("x", Str),)), returns=Str),
                ),
            ),
            "Overload[def f(x: builtins->int) -> builtins->int, def f(x: builtins->str) -> builtins->str]",
        ),
        # Parameters that are not those of a callable, as they are when a `ParamSpec` is specialized as them
        (m.Params(), "[]"),
        (m.Params(positional=(m.Param(None, Int), m.Param(None, Str))), "[builtins->int, builtins->str]"),
        (ANY_PARAMS, "..."),
        (dataclasses.replace(ANY_PARAMS, positional=(m.Param(None, Int),)), "Concatenate[builtins->int, ...]"),
        (
            m.Specialized(Color, m.Tuple.make((Int, m.Params(positional=(m.Param(None, Str),))))),
            "colors->Color[builtins->int, [builtins->str]]",
        ),
        (m.Specialized(Color, m.Tuple.make((ANY_PARAMS,))), "colors->Color[...]"),
        (m.Specialized(Color, m.Tuple.make((m.Concatenate(spec=Ps),))), "colors->Color[Ps@a->C]"),
        (
            m.Specialized(Color, m.Tuple.make((m.Concatenate(positional=(m.Param(None, Int),), spec=Ps),))),
            "colors->Color[Concatenate[builtins->int, Ps@a->C]]",
        ),
        (m.Type(Int), "type[builtins->int]"),
        (m.TypeAny(), "type[Any]"),
        (m.GetAttr(m.Type(Int), "real"), "type[builtins->int].real"),
        (m.Specialized(Proto, m.Tuple.make((Int, Str))), "protos->Proto[builtins->int, builtins->str]"),
        (m.Specialized(Movie, m.Tuple.make((Int, Str))), "movies->Movie[builtins->int, builtins->str]"),
        (m.TypedDict(Movie, (), (), (m.DictField("name", Str),)), "movies->Movie(TypedDict)"),
        (m.DictField("name", Str), "name: builtins->str"),
        (m.DictField("name", Str, required=False), "name: NotRequired[builtins->str]"),
        (m.DictField("name", Str, readonly=True), "name: ReadOnly[builtins->str]"),
        (m.DictField("name", Str, required=False, readonly=True), "name: NotRequired[ReadOnly[builtins->str]]"),
        (m.Literal.make(m.EnumValue(Color, "RED", 1)), "Literal[colors->Color.RED]"),
        (m.Field("x", Int), "x: builtins->int"),
        (m.Field("x", Int, readonly=True, class_var=True), "x: ClassVar[ReadOnly[builtins->int]]"),
        (m.Field("x", Int, t_set=Str), "x: builtins->int (set: builtins->str)"),
        (m.Field("f", m.Method(fn=m.FnName("a->C.f"))), "f: a->C.f"),
        (m.NotIsSubTypeError(Int, Str, "{a} is not {b}"), "builtins->int is not builtins->str"),
    ],
)
def test_repr(t: object, expected: str) -> None:
    assert repr(t) == expected


def test_not_is_subtype_because_lines() -> None:
    reason = m.NotIsSubType(Int, Str, "{a} is not {b}")
    assert repr(m.NotIsSubType(Int, Str, "{a} is not {b}", [reason, reason])) == (
        "builtins->int is not builtins->str because:\n"
        "  builtins->int is not builtins->str\n"
        "  builtins->int is not builtins->str"
    )


def test_callable_overloads() -> None:
    def fn(t: m.MetaType, overloads: tuple[m.Callable, ...] = ()) -> m.Callable:
        parameters = m.Params(either=(m.Param("x", t),))
        return m.Callable(name=m.FnName("a->f"), parameters=parameters, returns=t, overloads=overloads)

    plain = fn(Int)
    overloaded = fn(m.Any(), (fn(Int), fn(Str)))

    # Every overload is walked, along with the implementation
    assert m.swap(overloaded, Int, Color) == fn(m.Any(), (fn(Color), fn(Str)))
    assert m.swap(overloaded, m.Any(), Color) == fn(Color, (fn(Int), fn(Str)))

    # `map` is of each overload, and leaves out the ones that there is nothing for
    assert m.walk_fn(plain, lambda f: None if f.returns == Int else f) is None
    assert m.walk_fn(plain, lambda f: dataclasses.replace(f, returns=Str)) == dataclasses.replace(plain, returns=Str)
    assert m.walk_fn(overloaded, lambda f: None if f.returns == Int else f) == fn(m.Any(), (fn(Str),))
    assert m.walk_fn(overloaded, lambda f: None if f.returns in (Int, Str) else f) is None
    assert m.walk_fn(overloaded, lambda f: None if f.returns == m.Any() else f) is None
