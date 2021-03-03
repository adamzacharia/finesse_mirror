"""CLI info command tests."""

import pytest
from finesse.__main__ import info
from .util import sanitized_output

pytestmark = pytest.mark.skip(reason="doesn't reset global state - see #260")


def test_info(cli, input_file):
    """Test info output."""
    cli_result = cli.invoke(info, [input_file.name])
    assert "Summary:" in sanitized_output(cli_result)
    assert cli_result.exit_code == 0
