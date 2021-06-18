import pytest
from finesse.script.generator import ElementContainer


@pytest.fixture
def spec(spec, fake_element_pos_kw_only_param_cls):
    spec.register_element(
        ("fake_element",),
        {
            "setter": fake_element_pos_kw_only_param_cls,
            "getter": fake_element_pos_kw_only_param_cls,
        },
    )
    return spec


@pytest.mark.parametrize(
    "args,kwargs,keyword_defaults,prefer_keywords,expected",
    (
        # NOTE: fake_element_pos_kw_only_param_cls takes a as positional-only, b as
        # either, and c as keyword-only; b and c default to None.
        # No optional arguments.
        ([None], {}, False, False, "none"),
        ([None], {}, False, True, "none"),
        ([None], {}, True, False, "none none c=none"),
        ([None], {}, True, True, "none b=none c=none"),
        ([1], {}, False, False, "1"),
        ([1], {}, False, True, "1"),
        ([1], {}, True, False, "1 none c=none"),
        ([1], {}, True, True, "1 b=none c=none"),
        # Optional-as-positional arguments.
        ([1, 2], {}, False, False, "1 2"),
        ([1, 2], {}, False, True, "1 b=2"),
        ([1, 2], {}, True, False, "1 2 c=none"),
        ([1, 2], {}, True, True, "1 b=2 c=none"),
        ([1, 2], {"c": 3}, False, False, "1 2 c=3"),
        ([1, 2], {"c": 3}, False, True, "1 b=2 c=3"),
        ([1, 2], {"c": 3}, True, False, "1 2 c=3"),
        ([1, 2], {"c": 3}, True, True, "1 b=2 c=3"),
        # Optional-as-keyword arguments.
        ([1], {"b": 2}, False, False, "1 2"),
        ([1], {"b": 2}, False, True, "1 b=2"),
        ([1], {"b": 2}, True, False, "1 2 c=none"),
        ([1], {"b": 2}, True, True, "1 b=2 c=none"),
        ([1], {"b": 2, "c": 3}, False, False, "1 2 c=3"),
        ([1], {"b": 2, "c": 3}, False, True, "1 b=2 c=3"),
        ([1], {"b": 2, "c": 3}, True, False, "1 2 c=3"),
        ([1], {"b": 2, "c": 3}, True, True, "1 b=2 c=3"),
    ),
)
def test_parameters(
    unbuilder,
    fake_element_pos_kw_only_param_cls,
    args,
    kwargs,
    keyword_defaults,
    prefer_keywords,
    expected,
):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_pos_kw_only_param_cls("myel", *args, **kwargs)),
        keyword_defaults=keyword_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == f"fake_element myel {expected}"
