import pytest


@pytest.fixture
def unbuilder(unbuilder, fake_analysis_cls):
    unbuilder.spec.register_analysis(
        ("fake_analysis",), {"setter": fake_analysis_cls, "getter": fake_analysis_cls}
    )
    return unbuilder


@pytest.mark.parametrize(
    "args,kwargs,expected",
    (
        ([], {}, "fake_analysis(a=none, b=none)"),
        ([None], {}, "fake_analysis(a=none, b=none)"),
        ([None, None], {}, "fake_analysis(a=none, b=none)"),
        ([None], {"b": None}, "fake_analysis(a=none, b=none)"),
        ([], {"a": None}, "fake_analysis(a=none, b=none)"),
        ([], {"b": None}, "fake_analysis(a=none, b=none)"),
        ([], {"a": None, "b": None}, "fake_analysis(a=none, b=none)"),
        ([1], {}, "fake_analysis(a=1, b=none)"),
        ([1, 2], {}, "fake_analysis(a=1, b=2)"),
        ([], {"a": 1}, "fake_analysis(a=1, b=none)"),
        ([], {"a": 1, "b": 2}, "fake_analysis(a=1, b=2)"),
    ),
)
def test_analysis(unbuilder, fake_analysis_cls, model, args, kwargs, expected):
    script = unbuilder.unbuild(fake_analysis_cls(*args, **kwargs))
    assert script == expected
