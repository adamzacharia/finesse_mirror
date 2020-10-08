"""Kat file parser parameter parsing unit tests."""

import pytest
from finesse.script import KatParserError


@pytest.mark.parametrize(
    "string,args,kwargs",
    (
        # Positional parameters only, i.e. Finesse 2 style (single line).
        ("1 0", [1, 0], {}),
        ("1 2 3 4 5 6 7 8 9 10", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], {}),
        ("1 'string' [1, 2, 3]", [1, "string", [1, 2, 3]], {}),
        # Positional parameters only, i.e. Finesse 2 style (multi line).
        ("(\n 1 0 \n)", [1, 0], {}),
        # Keyword parameters only (single line).
        ("P=1", [], {"P": 1}),
        ("P=1 phase=2", [], {"P": 1, "phase": 2}),
        # Keyword parameters only (multi line).
        ("(\n P=1 phase=0 f=10 \n)", [], {"P": 1, "phase": 0, "f": 10}),
        # Mixed (single line).
        ("1 2 P=1 phase=2", [1, 2], {"P": 1, "phase": 2}),
        # Mixed (multi line).
        ("(\n 1 phase=0 f=10 \n)", [1], {"phase": 0, "f": 10}),
    ),
)
def test_parameters(syntax_parser, string, args, kwargs):
    """Test valid parameters in various styles."""
    result = syntax_parser.parse(f"model fakefield {string}")
    assert result["fakefield"].args == args
    assert result["fakefield"].kwargs == kwargs


@pytest.mark.parametrize(
    "string",
    (
        # Positional parameters after keyword parameters.
        "1 f=1 0",
        "1 f=1 'str'",
        # Multi-line and single-line parameter modes together.
        "1 f=1 (\n g=0 \n)",
        "(\n g=0\n ) 1 f=1",
    ),
)
def test_parameters_invalid(syntax_parser, string):
    """Test invalid parameters in various styles."""
    with pytest.raises(KatParserError):
        syntax_parser.parse(f"model fakefield {string}")


@pytest.mark.parametrize(
    "string,args,kwargs",
    (
        ("true", [True], {}),
        ("false", [False], {}),
        ("P=true", [], {"P": True}),
        ("P=false", [], {"P": False}),
    ),
)
def test_boolean(syntax_parser, string, args, kwargs):
    """Test that boolean parameters are correctly parsed."""
    result = syntax_parser.parse(f"model fakefield {string}")
    assert result["fakefield"].args == args
    assert result["fakefield"].kwargs == kwargs


@pytest.mark.parametrize(
    "string,args,kwargs",
    (
        ('"true"', [True], {}),
        ('"false"', [False], {}),
        ("True", [True], {}),
        ("False", [False], {}),
        ("trUE", [True], {}),
        ("falSE", [False], {}),
        ("P='true'", [], {"P": True}),
        ("P='false'", [], {"P": False}),
        ("P='True'", [], {"P": True}),
        ("P='False'", [], {"P": False}),
        ("P=trUE", [], {"P": True}),
        ("P=falSE", [], {"P": False}),
    ),
)
def test_boolean_invalid(syntax_parser, string, args, kwargs):
    """Test that invalid boolean parameters are not parsed as boolean."""
    result = syntax_parser.parse(f"model fakefield {string}")
    if args:
        assert result["fakefield"].args != args
    if kwargs:
        assert result["fakefield"].kwargs != kwargs


def test_reserved_keyword_as_keyword_argument_key(syntax_parser, mock_katspec_instance):
    """Test that keywords can be used as keyword argument keys.

    https://chat.ligo.org/ligo/pl/u4bwwuxknfra8rnjuwrrxzz5do
    """
    # x should be a reserved keyword.
    assert "x" in mock_katspec_instance.keywords
    result = syntax_parser.parse("model fakefield x=1")
    assert result["fakefield"].args == []
    assert result["fakefield"].kwargs == {"x": 1}
