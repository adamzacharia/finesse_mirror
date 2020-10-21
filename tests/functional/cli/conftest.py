"""CLI fixtures.

See the `Click testing documentation <https://click.palletsprojects.com/en/7.x/testing/>`__.
"""

import pytest
from click.testing import CliRunner


@pytest.fixture
def cli():
    return CliRunner()
