"""CLI config command tests."""

import pytest
from finesse.__main__ import config, config_reset
from finesse.config import FinesseConfig
from .util import sanitized_output

pytestmark = pytest.mark.skip(reason="doesn't reset global state - see #260")


@pytest.fixture(scope="module")
def dumped_config(request, cli):
    """The dumped configuration table."""
    return sanitized_output(cli.invoke(config, ["--dump"]))


def test_paths(cli):
    """Test printing the config paths."""
    cli_result = cli.invoke(config)
    output = sanitized_output(cli_result)

    for path in FinesseConfig().user_config_paths().values():
        assert str(path.resolve()) in output

    assert cli_result.exit_code == 0


@pytest.mark.parametrize(
    "key,value",
    [(k, v) for s in FinesseConfig().sections() for k, v in FinesseConfig().items(s)],
)
def test_dump(dumped_config, key, value):
    """Test config dump."""
    assert key in dumped_config
    assert value in dumped_config


def test_user_config_reset(monkeypatch, tmp_path, cli):
    """Test user config reset."""
    # Mock the user config location and write the default user config there.
    monkeypatch.setattr(FinesseConfig, "user_config_dir", lambda: tmp_path)
    FinesseConfig().write_user_config()

    # String to write into the current (temporary) config to verify it gets reset.
    test_message = "# __TEST__"

    # Add test message to existing config and verify it's there.
    with FinesseConfig().user_config_path().open("w") as fobj:
        fobj.writelines([test_message])
    with FinesseConfig().user_config_path().open("r") as fobj:
        lines = fobj.readlines()
    assert test_message in lines

    # Reset the config and verify the test message is gone.
    cli_result = cli.invoke(config_reset, ["--yes"])
    assert cli_result.exit_code == 0
    with FinesseConfig().user_config_path().open("r") as fobj:
        lines = fobj.readlines()
    assert test_message not in lines
