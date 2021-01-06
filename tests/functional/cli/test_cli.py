"""CLI base group tests."""

from finesse.__main__ import cli as finesse_cli
from .util import sanitized_output


def test_banner(cli):
    """Test printing the banner."""
    assert "Frequency domain INterferomEter Simulation SoftwarE" in sanitized_output(
        cli.invoke(finesse_cli, ["--banner"])
    )
