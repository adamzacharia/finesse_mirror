"""CLI fixtures.

See the `Click testing documentation <https://click.palletsprojects.com/en/7.x/testing/>`__.
"""

import pytest
from click.testing import CliRunner


@pytest.fixture
def cli():
    """CLI runner for use in tests."""
    return CliRunner()


@pytest.fixture
def isolated_cli(cli):
    """CLI runner for use in tests, with isolated working directory."""
    with cli.isolated_filesystem():
        yield cli
