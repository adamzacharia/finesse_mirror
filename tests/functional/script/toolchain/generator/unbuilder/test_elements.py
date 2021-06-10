import pytest
from finesse.script.generator import ElementContainer


@pytest.fixture
def unbuilder(unbuilder, fake_element_noparam_cls):
    unbuilder.spec.register_element(
        ("fake_noparam",),
        {"setter": fake_element_noparam_cls, "getter": fake_element_noparam_cls},
    )
    return unbuilder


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
        # Not arguments, but varying levels of whitespace.
        ("fake_noparam myelement", "myelement"),
        ("fake_noparam  myelement", "myelement"),
        ("fake_noparam       myelement", "myelement"),
        # Arguments and varying levels of whitespace.
        ("fake_noparam myelement a=1 b=2", "myelement"),
        ("fake_noparam myelement a=1.1 b=2", "myelement"),
        ("fake_noparam myelement a=1. b=2.", "myelement"),
        ("fake_noparam   myelement    a=1.      b=2.", "myelement"),
    ),
)
def test_element_with_reference(unbuilder, compiler, script, model_path):
    model = compiler.compile(script)
    new_script = unbuilder.unbuild(
        ElementContainer(model.reduce_get_attr(model_path)),
        ref_graph=model.syntax_graph,
        ref_node="kat.0",  # Assume provided script contains exactly 1 element.
    )
    assert script == new_script
