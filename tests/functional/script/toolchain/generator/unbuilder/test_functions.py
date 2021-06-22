from inspect import Parameter as SigParameter
import pytest
from finesse.symbols import FUNCTIONS, OPERATORS
from finesse.script.adapter import DumpParameter, GetterProxy
from finesse.script.generator import ElementContainer, CommandContainer


@pytest.fixture
def fake_command_datastore():
    """Datastore for storing global state in command tests.

    This substitutes the model object in some tests.
    """

    class struct:
        def __init__(self):
            self.a = None
            self.b = None
            self.c = None

    return struct()


@pytest.fixture
def fake_command_setter(fake_command_datastore):
    def fake_command_setter_wrapper(a, /, b=None, *, c=None):
        fake_command_datastore.a = a
        fake_command_datastore.b = b
        fake_command_datastore.c = c

    return fake_command_setter_wrapper


@pytest.fixture
def fake_command_getter():
    class FakeCommandGetterProxy(GetterProxy):
        def __call__(self, datastore):
            return (
                False,
                {
                    "a": DumpParameter(
                        "a",
                        datastore.a,
                        default=SigParameter.empty,
                        kind=SigParameter.POSITIONAL_ONLY,
                    ),
                    "b": DumpParameter(
                        "b",
                        datastore.b,
                        default=None,
                        kind=SigParameter.POSITIONAL_OR_KEYWORD,
                    ),
                    "c": DumpParameter(
                        "c", datastore.c, default=None, kind=SigParameter.KEYWORD_ONLY
                    ),
                },
            )

    return FakeCommandGetterProxy()


@pytest.fixture
def spec(spec, fake_command_setter, fake_command_getter, fake_element_cls):
    spec.register_command(
        "fake_command",
        {
            "setter": fake_command_setter,
            "getter": fake_command_getter,
            "singular": True,
        },
    )
    spec.register_element(
        ("fake_element",), {"setter": fake_element_cls, "getter": fake_element_cls}
    )
    spec.binary_operators["-"] = OPERATORS["__sub__"]
    spec.unary_operators["-"] = FUNCTIONS["neg"]
    spec.expression_functions["sin"] = FUNCTIONS["sin"]
    spec.expression_functions["arctan2"] = FUNCTIONS["arctan2"]

    return spec


@pytest.mark.parametrize(
    "args,kwargs,keyword_defaults,prefer_keywords,expected",
    (
        # No optional arguments.
        ([None], {}, False, False, "none"),
        ([None], {}, False, True, "none"),
        ([None], {}, True, False, "none, none, c=none"),
        ([None], {}, True, True, "none, b=none, c=none"),
        ([1], {}, False, False, "1"),
        ([1], {}, False, True, "1"),
        ([1], {}, True, False, "1, none, c=none"),
        ([1], {}, True, True, "1, b=none, c=none"),
        # Optional-as-positional arguments.
        ([1, 2], {}, False, False, "1, 2"),
        ([1, 2], {}, False, True, "1, b=2"),
        ([1, 2], {}, True, False, "1, 2, c=none"),
        ([1, 2], {}, True, True, "1, b=2, c=none"),
        ([1, 2], {"c": 3}, False, False, "1, 2, c=3"),
        ([1, 2], {"c": 3}, False, True, "1, b=2, c=3"),
        ([1, 2], {"c": 3}, True, False, "1, 2, c=3"),
        ([1, 2], {"c": 3}, True, True, "1, b=2, c=3"),
        # Optional-as-keyword arguments.
        ([1], {"b": 2}, False, False, "1, 2"),
        ([1], {"b": 2}, False, True, "1, b=2"),
        ([1], {"b": 2}, True, False, "1, 2, c=none"),
        ([1], {"b": 2}, True, True, "1, b=2, c=none"),
        ([1], {"b": 2, "c": 3}, False, False, "1, 2, c=3"),
        ([1], {"b": 2, "c": 3}, False, True, "1, b=2, c=3"),
        ([1], {"b": 2, "c": 3}, True, False, "1, 2, c=3"),
        ([1], {"b": 2, "c": 3}, True, True, "1, b=2, c=3"),
    ),
)
def test_function(
    unbuilder,
    fake_command_setter,
    fake_command_datastore,
    args,
    kwargs,
    keyword_defaults,
    prefer_keywords,
    expected,
):
    # Fill in the values.
    fake_command_setter(*args, **kwargs)

    adapter = unbuilder.spec.commands["fake_command"]
    params = adapter.get(fake_command_datastore)
    script = unbuilder.unbuild(
        CommandContainer(adapter, params),
        keyword_defaults=keyword_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == f"fake_command({expected})"


@pytest.mark.parametrize("keyword_defaults", (True, False))
@pytest.mark.parametrize(
    "function,expected",
    (
        (FUNCTIONS["neg"](1), "-1"),
        (FUNCTIONS["sin"](1), "sin(1)"),
        (FUNCTIONS["arctan2"](1, 2), "arctan2(1, 2)"),
    ),
)
def test_expression_function(
    unbuilder, fake_element_cls, model, function, expected, keyword_defaults
):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_cls("myel1", a=function)),
        keyword_defaults=keyword_defaults,
    )
    defaults = " b=none" if keyword_defaults else ""
    assert script == f"fake_element myel1 a={expected}{defaults}"
