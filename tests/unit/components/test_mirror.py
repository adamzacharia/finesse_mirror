# pylint: disable=no-member

"""Mirror unit tests."""

import pytest
from finesse.components import Mirror
from . import TestSurface


@pytest.fixture
def component():
    return Mirror


class TestMirror(TestSurface):
    pass
