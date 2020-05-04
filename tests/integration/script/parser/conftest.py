"""Parser integration test fixtures."""

import pytest
from finesse.script.spec import KatSpec


@pytest.fixture
def mock_katspec_instance():
    """Fixture to return a unique (non-singleton) KatSpec instance.

    This resets the singleton instance dict after yielding the spec object.
    """
    KatSpec._instances = {}
    yield KatSpec()
    KatSpec._instances = {}
