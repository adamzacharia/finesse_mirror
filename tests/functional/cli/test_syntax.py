"""CLI syntax command tests."""

import pytest
from finesse.__main__ import syntax
from finesse.script.spec import KatSpec
from .util import sanitized_output


@pytest.fixture(scope="module")
def spec():
    return KatSpec()


def test_syntax(cli, spec):
    """Test syntax output."""
    cli_result = cli.invoke(syntax)
    output = sanitized_output(cli_result)
    assert cli_result.exit_code == 0
    for directive in spec.directives:
        assert directive in output
