from __future__ import annotations
from typing import Any, Callable
from slypy import check, metatypes as m, runtime
from slypy.check.subtype import get_attr

import pytest
from slypy.typeshed import builtins
from tests import helpers


class Methods:
    def method(self, x: int) -> str:
        return ""

    @classmethod
    def class_method(cls, x: int) -> str:
        return ""

    @staticmethod
    def static_method(x: int) -> str:
        return ""


class MethodParent[T]:
    def f(self) -> T: ...  # type: ignore[empty-body]


class MethodChild[T](MethodParent[T]): ...


class MethodGrandChild[T](MethodChild[T]): ...


class MethodStar:
    def f(*args: object) -> int:
        return 1

    def g(*args: Any, **kwargs: Any) -> int:
        return 1


def test_method_as_fn() -> None:
    r, s = helpers.registry(builtins.int, builtins.str, MethodParent, MethodChild)

    defined_on = m.ClassSpecialized(
        m.ClassName("tests.check.test_methods->MethodParent"),
        (m.ClassName("builtins->int"),),
    )
    fn = m.FnName("tests.check.test_methods->MethodParent.f")
    self_var = m.self_typevar(defined_on)
    assert get_attr(r, m.GetAttr(m.Type(defined_on), "f")) == m.Callable(
        name=fn,
        type_vars=(self_var,),
        parameters=(
            m.Parameter(
                kind=m.ParameterKind.POSITIONAL_OR_KEYWORD,
                name="self",
                t=self_var,
            ),
        ),
        returns=m.ClassName("builtins->int"),
    )


# result: b = cast(a, None)
_method_1: Callable[[int], str] = Methods().method
_method_2: Callable[[int], str] = Methods.method  # type: ignore[assignment]
_method_3: Callable[[Methods, int], str] = Methods.method
_method_4: Callable[[int], str] = Methods().class_method
_method_5: Callable[[int], str] = Methods.class_method
_method_6: Callable[[Methods, int], str] = Methods.class_method  # type: ignore[assignment]
_method_7: Callable[[int], str] = Methods().static_method
_method_8: Callable[[int], str] = Methods.static_method
_method_9: Callable[[Methods, int], str] = Methods.static_method  # type: ignore[assignment]
_method_10: Callable[[], int] = MethodParent[int]().f
_method_11: Callable[[], str] = MethodParent[int]().f  # type: ignore[assignment]
_method_12: Callable[[MethodParent[int]], int] = MethodParent[int].f
_method_13: Callable[[MethodChild[int]], int] = MethodParent[int].f
_method_14: Callable[[MethodParent[str]], int] = MethodParent[int].f  # type: ignore[assignment]
_method_15: Callable[[MethodChild[str]], int] = MethodParent[int].f  # type: ignore[assignment]
# An inherited method still takes the class it is defined on, not the class it is accessed on
_method_16: Callable[[], int] = MethodChild[int]().f
_method_17: Callable[[], str] = MethodChild[int]().f  # type: ignore[assignment]
_method_18: Callable[[MethodParent[int]], int] = MethodChild[int].f
_method_19: Callable[[MethodChild[int]], int] = MethodChild[int].f
_method_20: Callable[[MethodParent[str]], int] = MethodChild[int].f  # type: ignore[assignment]
_method_21: Callable[[MethodChild[str]], int] = MethodChild[int].f  # type: ignore[assignment]
# `self` can be the first of `*args`, which still takes the rest of them
_method_22: Callable[[int, str], int] = MethodStar().f
_method_23: Callable[[int, str], str] = MethodStar().f  # type: ignore[assignment]
_method_24: Callable[[int, str], int] = MethodStar().g
_method_25: Callable[[MethodStar, int], int] = MethodStar.f


@pytest.mark.parametrize(
    "a, method_name, b, expected",
    [
        (Methods, "method", Callable[[int], str], True),
        (type[Methods], "method", Callable[[int], str], False),
        (type[Methods], "method", Callable[[Methods, int], str], True),
        (Methods, "class_method", Callable[[int], str], True),
        (type[Methods], "class_method", Callable[[int], str], True),
        (type[Methods], "class_method", Callable[[Methods, int], str], False),
        (Methods, "static_method", Callable[[int], str], True),
        (type[Methods], "static_method", Callable[[int], str], True),
        (type[Methods], "static_method", Callable[[Methods, int], str], False),
        (MethodParent[int], "f", Callable[[], int], True),
        (MethodParent[int], "f", Callable[[], str], False),
        (type[MethodParent[int]], "f", Callable[[MethodParent[int]], int], True),
        (type[MethodParent[int]], "f", Callable[[MethodChild[int]], int], True),
        (type[MethodParent[int]], "f", Callable[[MethodParent[str]], int], False),
        (type[MethodParent[int]], "f", Callable[[MethodChild[str]], int], False),
        (MethodChild[int], "f", Callable[[], int], True),
        (MethodChild[int], "f", Callable[[], str], False),
        (type[MethodChild[int]], "f", Callable[[MethodParent[int]], int], True),
        (type[MethodChild[int]], "f", Callable[[MethodChild[int]], int], True),
        (type[MethodChild[int]], "f", Callable[[MethodParent[str]], int], False),
        (type[MethodChild[int]], "f", Callable[[MethodChild[str]], int], False),
        (MethodStar, "f", Callable[[int, str], int], True),
        (MethodStar, "f", Callable[[int, str], str], False),
        (MethodStar, "g", Callable[[int, str], int], True),
        (type[MethodStar], "f", Callable[[MethodStar, int], int], True),
    ],
    ids=helpers.id_repr,
)
def test_issubtype_methods(a: m.MetaType, method_name: str, b: m.MetaType, expected: bool) -> None:
    r, s = helpers.registry(builtins.int, builtins.str)
    actual = helpers.issubtype_attr(r, s, a, method_name, b)
    assert (actual is None) == expected, repr(actual)


def test_get_attr_missing() -> None:
    r, s = helpers.registry()
    name = runtime.assert_name_class(runtime.convert_and_add(r, s, Methods))
    missing = m.GetAttr(name, "missing")
    assert get_attr(r, missing) == m.Unknown()
    assert check.issubtype(r, missing, m.ClassName("builtins->object")) is not None
    assert check.issubtype(r, m.ClassName("builtins->object"), missing) is not None
