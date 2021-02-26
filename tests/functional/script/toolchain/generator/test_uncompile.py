import pytest


@pytest.fixture
def uncompiler(uncompiler, fake_element_cls):
    uncompiler.spec.register_element(("fake_element",), fake_element_cls)

    return uncompiler


@pytest.mark.parametrize(
    "name, args,kwargs,expected",
    (
        ("myelement", [], {}, "fake_element myelement a=none b=none"),
        ("myelement", [None], {}, "fake_element myelement a=none b=none"),
        ("myelement", [None, None], {}, "fake_element myelement a=none b=none"),
        ("myelement", [None], {"b": None}, "fake_element myelement a=none b=none"),
        ("myelement", [], {"a": None}, "fake_element myelement a=none b=none"),
        ("myelement", [], {"b": None}, "fake_element myelement a=none b=none"),
        (
            "myelement",
            [],
            {"a": None, "b": None},
            "fake_element myelement a=none b=none",
        ),
        ("myelement", [1], {}, "fake_element myelement a=1 b=none"),
        ("myelement", [1, 2], {}, "fake_element myelement a=1 b=2"),
        ("myelement", [], {"a": 1}, "fake_element myelement a=1 b=none"),
        ("myelement", [], {"a": 1, "b": 2}, "fake_element myelement a=1 b=2"),
    ),
)
def test_element(uncompiler, fake_element_cls, model, name, args, kwargs, expected):
    model.add(fake_element_cls(name, *args, **kwargs))
    assert uncompiler.uncompile(model) == expected
