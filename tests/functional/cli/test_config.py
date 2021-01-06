"""CLI config command tests."""

import pytest
from finesse.__main__ import config
from finesse.config import FinesseConfig
from .util import sanitized_output


@pytest.fixture(scope="module")
def dumped_config(request, cli):
    """The dumped configuration table."""
    return sanitized_output(cli.invoke(config, ["--dump"]))


def test_paths(cli):
    """Test printing the config paths."""
    output = sanitized_output(cli.invoke(config))

    for path in FinesseConfig().user_config_paths().values():
        assert str(path.resolve()) in output


@pytest.mark.parametrize(
    "key,value",
    [(k, v) for s in FinesseConfig().sections() for k, v in FinesseConfig().items(s)],
)
def test_dump(dumped_config, key, value):
    """Test config dump."""
    assert key in dumped_config
    assert value in dumped_config
