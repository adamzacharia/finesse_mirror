# pylint: disable=no-member

"""Beamsplitter unit tests."""

import pytest
from finesse.components import Beamsplitter
from . import TestSurface


@pytest.fixture
def component():
    return Beamsplitter


class TestBeamsplitter(TestSurface):
    pass
