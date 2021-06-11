import pytest
from finesse.script.generator import ElementContainer


@pytest.fixture
def spec(spec, fake_element_noparam_cls):
    spec.register_element(
        ("fake_noparam", "fake"),
        {"setter": fake_element_noparam_cls, "getter": fake_element_noparam_cls},
    )
    return spec


@pytest.mark.parametrize(
    "name,args,kwargs,expected",
    (
        ("myelement", [], {}, "fake_noparam myelement a=none b=none"),
        ("myelement", [None], {}, "fake_noparam myelement a=none b=none"),
        ("myelement", [None, None], {}, "fake_noparam myelement a=none b=none"),
        ("myelement", [None], {"b": None}, "fake_noparam myelement a=none b=none"),
        ("myelement", [], {"a": None}, "fake_noparam myelement a=none b=none"),
        ("myelement", [], {"b": None}, "fake_noparam myelement a=none b=none"),
        (
            "myelement",
            [],
            {"a": None, "b": None},
            "fake_noparam myelement a=none b=none",
        ),
        ("myelement", [1], {}, "fake_noparam myelement a=1 b=none"),
        ("myelement", [1, 2], {}, "fake_noparam myelement a=1 b=2"),
        ("myelement", [], {"a": 1}, "fake_noparam myelement a=1 b=none"),
        ("myelement", [], {"a": 1, "b": 2}, "fake_noparam myelement a=1 b=2"),
    ),
)
def test_element(
    unbuilder, fake_element_noparam_cls, model, name, args, kwargs, expected
):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_noparam_cls(name, *args, **kwargs))
    )
    assert script == expected


@pytest.mark.parametrize(
    "script,model_path",
    (
        # Aliases and whitespace.
        ("fake_noparam myelement", "myelement"),
        ("fake_noparam  myelement", "myelement"),
        ("fake myelement", "myelement"),
        ("fake  myelement", "myelement"),
        # Positional arguments.
        ("fake_noparam myelement 1 2", "myelement"),
        ("fake_noparam myelement 1. 2", "myelement"),
        ("fake_noparam myelement 1. 2.", "myelement"),
        ("fake_noparam myelement  1.  2.", "myelement"),
        # Keyword arguments.
        ("fake_noparam myelement a=1 b=2", "myelement"),
        ("fake_noparam myelement a=1.1 b=2", "myelement"),
        ("fake_noparam myelement a=1. b=2.", "myelement"),
        ("fake_noparam   myelement    a=1.      b=2.", "myelement"),
        # Mixed arguments.
        ("fake_noparam myelement 1 b=2", "myelement"),
        ("fake_noparam myelement 1.1 b=2", "myelement"),
        ("fake_noparam myelement 1. b=2.", "myelement"),
        ("fake_noparam   myelement    1.      b=2.", "myelement"),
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
