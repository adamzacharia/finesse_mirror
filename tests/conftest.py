"""Test fixtures shared by all tests."""

import pytest
from finesse import Model
from finesse.script import KatParser, LegacyKatParser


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
