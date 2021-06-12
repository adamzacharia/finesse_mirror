import pytest
from finesse.script.generator import ElementContainer


@pytest.fixture
def spec(spec, fake_element_cls):
    spec.register_element(
        ("fake_element", "fake"),
        {"setter": fake_element_cls, "getter": fake_element_cls},
    )
    return spec


@pytest.mark.parametrize("keyword_defaults", (True, False))
@pytest.mark.parametrize(
    "name,args,kwargs,expected,expected_with_defaults",
    (
        # expected/expected_with_defaults are for when keyword_defaults is False/True.
        (
            "myelement",
            [],
            {},
            "fake_element myelement",
            "fake_element myelement a=none b=none",
        ),
        (
            "myelement",
            [None],
            {},
            "fake_element myelement",
            "fake_element myelement a=none b=none",
        ),
        (
            "myelement",
            [None, None],
            {},
            "fake_element myelement",
            "fake_element myelement a=none b=none",
        ),
        (
            "myelement",
            [None],
            {"b": None},
            "fake_element myelement",
            "fake_element myelement a=none b=none",
        ),
        (
            "myelement",
            [],
            {"a": None},
            "fake_element myelement",
            "fake_element myelement a=none b=none",
        ),
        (
            "myelement",
            [],
            {"b": None},
            "fake_element myelement",
            "fake_element myelement a=none b=none",
        ),
        (
            "myelement",
            [],
            {"a": None, "b": None},
            "fake_element myelement",
            "fake_element myelement a=none b=none",
        ),
        (
            "myelement",
            [1.0],
            {},
            "fake_element myelement a=1.0",
            "fake_element myelement a=1.0 b=none",
        ),
        (
            "myelement",
            [1.0, 2.0],
            {},
            "fake_element myelement a=1.0 b=2.0",
            "fake_element myelement a=1.0 b=2.0",
        ),
        (
            "myelement",
            [],
            {"a": 1.0},
            "fake_element myelement a=1.0",
            "fake_element myelement a=1.0 b=none",
        ),
        (
            "myelement",
            [],
            {"a": 1.0, "b": 2.0},
            "fake_element myelement a=1.0 b=2.0",
            "fake_element myelement a=1.0 b=2.0",
        ),
    ),
)
def test_element(
    unbuilder,
    fake_element_cls,
    model,
    name,
    args,
    kwargs,
    expected,
    expected_with_defaults,
    keyword_defaults,
):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_cls(name, *args, **kwargs)),
        keyword_defaults=keyword_defaults,
    )
    reference = expected_with_defaults if keyword_defaults else expected
    assert script == reference


@pytest.mark.parametrize(
    "script,model_path",
    (
        # Aliases and whitespace.
        ("fake_element myelement", "myelement"),
        ("fake_element  myelement", "myelement"),
        ("fake myelement", "myelement"),
        ("fake  myelement", "myelement"),
        # Positional arguments.
        ("fake_element myelement 1 2", "myelement"),
        ("fake_element myelement 1. 2", "myelement"),
        ("fake_element myelement 1. 2.", "myelement"),
        ("fake_element myelement  1.  2.", "myelement"),
        # Keyword arguments.
        ("fake_element myelement a=1 b=2", "myelement"),
        ("fake_element myelement a=1.1 b=2", "myelement"),
        ("fake_element myelement a=1. b=2.", "myelement"),
        ("fake_element   myelement    a=1.      b=2.", "myelement"),
        # Mixed arguments.
        ("fake_element myelement 1 b=2", "myelement"),
        ("fake_element myelement 1.1 b=2", "myelement"),
        ("fake_element myelement 1. b=2.", "myelement"),
        ("fake_element   myelement    1.      b=2.", "myelement"),
    ),
)
def test_element__existing_syntax_graph(unbuilder, compiler, script, model_path):
    model = compiler.compile(script)
    new_script = unbuilder.unbuild(
        ElementContainer(model.reduce_get_attr(model_path)),
        ref_graph=model.syntax_graph,
        ref_node="kat.0",  # Assume provided script contains exactly 1 element.
    )
    assert script == new_script
