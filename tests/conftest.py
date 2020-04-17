"""Test fixtures shared by all tests."""

import pytest
from finesse import Model


@pytest.fixture
def model():
    """Fixture for constructing an empty model."""
    return Model()
