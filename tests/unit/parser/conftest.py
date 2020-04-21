"""Parser test fixtures."""

import pytest
from finesse.script import KatParser, LegacyKatParser


@pytest.fixture(scope="module")
def parser():
    """Kat parser object."""
    return KatParser()


@pytest.fixture
def legacy_parser():
    """Kat legacy parser object."""
    return LegacyKatParser()
