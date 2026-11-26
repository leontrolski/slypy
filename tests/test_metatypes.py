from slypy import metatypes as m

import pytest

Int = m.ClassName("builtins->int")
Str = m.ClassName("builtins->str")
Color = m.ClassName("colors->Color")
Proto = m.ProtocolName("protos->Proto")


@pytest.mark.parametrize(
    "t, expected",
    [
        (m.Unknown(), "Unknown"),
        (m.Any(), "Any"),
        (m.Tuple(()), "tuple[()]"),
        (m.Tuple((Int, Str)), "tuple[builtins->int, builtins->str]"),
        (m.Tuple(Int), "tuple[builtins->int, ...]"),
        (m.Type(Int), "type[builtins->int]"),
        (m.TypeAny(), "type[Any]"),
        (m.GetAttr(m.Type(Int), "real"), "type[builtins->int].real"),
        (m.ProtocolSpecialized(Proto, (Int, Str)), "protos->Proto[builtins->int, builtins->str]"),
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
