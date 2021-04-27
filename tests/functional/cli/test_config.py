"""CLI config command tests."""

import pytest
from finesse.__main__ import config
from finesse.config import config_instance
from .util import sanitized_output


@pytest.fixture
def dumped_config(request, cli):
    """The dumped configuration table."""
    return sanitized_output(cli.invoke(config, ["--dump"]))


def test_paths(cli):
    """Test printing the config paths."""
    cli_result = cli.invoke(config)
    output = sanitized_output(cli_result)

    for path in config_instance().user_config_paths().values():
        assert str(path.resolve()) in output

    assert cli_result.exit_code == 0


@pytest.mark.parametrize(
    "key,value",
    [
        (k, v)
        for s in config_instance().sections()
        for k, v in config_instance().items(s)
    ],
)
def test_dump(dumped_config, key, value):
    """Test config dump."""
    assert key in dumped_config
    assert value in dumped_config
