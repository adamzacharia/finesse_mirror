import pytest


@pytest.mark.parametrize(
    "lambda0,keyword_defaults,prefer_keywords,expected",
    (
        (1550e-9, False, False, "lambda(1.55e-06)"),
        (1550e-9, False, True, "lambda(value=1.55e-06)"),
        (1550e-9, True, False, "lambda(1.55e-06)"),
        (1550e-9, True, True, "lambda(value=1.55e-06)"),
    ),
)
def test_lambda(
    model, unparse_command, lambda0, keyword_defaults, prefer_keywords, expected
):
    model.lambda0 = lambda0
    script = unparse_command(
        model,
        "lambda",
        keyword_defaults=keyword_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == expected
