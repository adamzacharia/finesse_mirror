"""Parser test fixtures."""

import pytest
from finesse.parse import get_parser


@pytest.fixture
def parser():
    """Kat parser object."""
    return get_parser()


@pytest.fixture
def legacy_parser():
    """Kat legacy parser object."""
    return get_parser(finesse2=True)
