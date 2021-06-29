import pytest


@pytest.mark.parametrize(
    "args,kwargs,directive_defaults,argument_defaults,prefer_keywords,expected",
    (
        # No lambda command.
        ([], {}, False, False, False, ""),
        ([], {}, False, False, True, ""),
        ([], {}, False, True, False, ""),
        ([], {}, False, True, True, ""),
        ([], {}, True, False, False, "lambda(1.064e-06)"),
        ([], {}, True, False, True, ""),
        ([], {}, True, True, False, ""),
        ([], {}, True, True, True, ""),
        # 1550nm.
        ([1550e-9], {}, False, False, False, "lambda(1.55e-06)"),
        ([1550e-9], {}, False, False, True, "lambda(value=1.55e-06)"),
        ([1550e-9], {}, False, True, False, "lambda(1.55e-06)"),
        ([1550e-9], {}, False, True, True, "lambda(value=1.55e-06)"),
    ),
)
def test_lambda(
    model,
    unparse_command,
    args,
    kwargs,
    directive_defaults,
    argument_defaults,
    prefer_keywords,
    expected,
):
    if args or kwargs:
        model.__class__.lambda0.fset(model, *args, **kwargs)

    script = unparse_command(
        model,
        "lambda",
        directive_defaults=directive_defaults,
        argument_defaults=argument_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == expected
