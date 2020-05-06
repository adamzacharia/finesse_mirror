"""Kat file parser custom action tests."""

import pytest
from finesse.analysis.actions import PrintModel


class MyPrinter(PrintModel):
    """Override PrintModel. Its name will then be MyPrinter."""


def test_custom_action_registration(parser, mock_katspec_instance):
    """Test that registering a custom action works."""
    mock_katspec_instance.register_action("myaction", MyPrinter)

    model = parser.parse("analysis myaction")
    assert model.analysis.name == MyPrinter.__name__


def test_custom_action_registration__existing_name_invalid(
    parser, mock_katspec_instance
):
    """Test that trying to register a custom action with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_action("xaxis", MyPrinter)
