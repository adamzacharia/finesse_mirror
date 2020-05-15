"""Test fixtures shared by all tests."""

import pytest
from finesse import Model
from finesse.script import KatParser, LegacyKatParser, KatGenerator
from finesse.script.spec import KatSpec


@pytest.fixture
def model():
    """Fixture for constructing an empty model."""
    return Model()


@pytest.fixture(scope="module")
def parser():
    """Kat parser object."""
    return KatParser()


@pytest.fixture
def legacy_parser():
    """Kat legacy parser object."""
    return LegacyKatParser()


@pytest.fixture(scope="module")
def generator():
    """Kat generator object."""
    return KatGenerator()


@pytest.fixture
def mock_katspec_instance():
    """Fixture to return a unique (non-singleton) KatSpec instance.

    This resets the singleton instance dict after yielding the spec object.
    """
    KatSpec._instances = {}
    yield KatSpec()
    KatSpec._instances = {}
