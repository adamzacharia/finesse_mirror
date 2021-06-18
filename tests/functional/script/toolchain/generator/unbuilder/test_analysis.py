from finesse.analysis.actions import Action
import pytest


@pytest.fixture
def fake_analysis_cls():
    class FakeAnalysis(Action):
        """A fake action."""

        def __init__(self, a, /, b=None, *, c=None):
            self.a = a
            self.b = b
            self.c = c

        def _do(self, state):
            raise NotImplementedError

        def _requests(self, model, memo, first=True):
            raise NotImplementedError

    return FakeAnalysis


@pytest.fixture
def spec(spec, fake_analysis_cls):
    spec.register_analysis(
        ("fake_analysis",), {"setter": fake_analysis_cls, "getter": fake_analysis_cls}
    )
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
def test_analysis(
    unbuilder,
    fake_analysis_cls,
    model,
    args,
    kwargs,
    keyword_defaults,
    prefer_keywords,
    expected,
):
    script = unbuilder.unbuild(
        fake_analysis_cls(*args, **kwargs),
        keyword_defaults=keyword_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == f"fake_analysis({expected})"
