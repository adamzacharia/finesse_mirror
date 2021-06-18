import pytest
from finesse.script import unparse
from finesse.script.generator import CommandContainer


@pytest.fixture
def unparse_command(spec):
    """Unparse `command`.

    This handles the internal generator wrangling required to unparse a single command.

    The optional argument `multi` can be set to `True` to handle commands that can be
    specified multiple times. In this case, the first
    """

    def _do_unparse(container, command, multi=False, **kwargs):
        adapter = spec.commands[command]
        params = adapter.get(container)

        import logging

        logging.getLogger(__name__).info(
            f"{params=}, {container=}, {container.modes_setting=}"
        )

        if params and multi:
            # Extract the first item in `params`.
            assert isinstance(params, list)
            params = params[0]

        # The command needs wrapped in a :class:`.CommandContainer` to make it unparse.
        return unparse(CommandContainer(adapter, params), **kwargs)

    return _do_unparse
