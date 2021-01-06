"""CLI info command tests."""

from finesse.__main__ import info
from .util import sanitized_output


def test_info(cli, input_file):
    """Test info output."""
    assert "Summary:" in sanitized_output(cli.invoke(info, [input_file.name]))
