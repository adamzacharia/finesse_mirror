import pytest
from finesse.script.generator import ElementContainer


@pytest.fixture
def spec(spec, fake_element_cls):
    spec.register_element(
        ("fake_element", "fake"),
        {"setter": fake_element_cls, "getter": fake_element_cls},
    )
    return spec


@pytest.mark.parametrize(
    "args,kwargs,keyword_defaults,expected",
    (
        # expected/expected_with_defaults are for when keyword_defaults is False/True.
        ([], {}, False, ""),
        ([], {}, True, "a=none b=none"),
        ([None], {}, False, ""),
        ([None], {}, True, "a=none b=none"),
        ([None, None], {}, False, ""),
        ([None, None], {}, True, "a=none b=none"),
        ([None], {"b": None}, False, ""),
        ([None], {"b": None}, True, "a=none b=none"),
        ([], {"a": None}, False, ""),
        ([], {"a": None}, True, "a=none b=none"),
        ([], {"b": None}, False, ""),
        ([], {"b": None}, True, "a=none b=none"),
        ([], {"a": None, "b": None}, False, ""),
        ([], {"a": None, "b": None}, True, "a=none b=none"),
        ([1.0], {}, False, "a=1.0"),
        ([1.0], {}, True, "a=1.0 b=none"),
        ([1.0, 2.0], {}, False, "a=1.0 b=2.0"),
        ([1.0, 2.0], {}, True, "a=1.0 b=2.0"),
        ([], {"a": 1.0}, False, "a=1.0"),
        ([], {"a": 1.0}, True, "a=1.0 b=none"),
        ([], {"a": 1.0, "b": 2.0}, False, "a=1.0 b=2.0"),
        ([], {"a": 1.0, "b": 2.0}, True, "a=1.0 b=2.0"),
    ),
)
def test_element(
    unbuilder, fake_element_cls, model, args, kwargs, keyword_defaults, expected
):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_cls("myel", *args, **kwargs)),
        keyword_defaults=keyword_defaults,
    )
    assert script == f"fake_element myel {expected}".rstrip()


@pytest.mark.parametrize(
    "script",
    (
        # Aliases and whitespace.
        ("fake_element myel"),
        ("fake_element  myel"),
        ("fake myel"),
        ("fake  myel"),
        # Positional arguments.
        ("fake_element myel 1 2"),
        ("fake_element myel 1. 2"),
        ("fake_element myel 1. 2."),
        ("fake_element myel  1.  2."),
        # Keyword arguments.
        ("fake_element myel a=1 b=2"),
        ("fake_element myel a=1.1 b=2"),
        ("fake_element myel a=1. b=2."),
        ("fake_element   myel    a=1.      b=2."),
        # Mixed arguments.
        ("fake_element myel 1 b=2"),
        ("fake_element myel 1.1 b=2"),
        ("fake_element myel 1. b=2."),
        ("fake_element   myel    1.      b=2."),
    ),
)
def test_element__existing_syntax_graph(unbuilder, compiler, script):
    model = compiler.compile(script)
    new_script = unbuilder.unbuild(
        ElementContainer(model.reduce_get_attr("myel")),
        ref_graph=model.syntax_graph,
        ref_node="kat.0",  # Assume provided script contains exactly 1 element.
    )
    assert script == new_script
