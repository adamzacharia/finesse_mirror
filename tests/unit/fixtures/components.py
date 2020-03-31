"""Component fixtures."""

import pytest
from finesse.components import Beamsplitter, Mirror


@pytest.fixture
def mirror():
    return Mirror("m1", R=0.9, T=0.09, L=0.01)


@pytest.fixture
def beamsplitter():
    return Beamsplitter("bs1", R=0.9, T=0.09, L=0.01)
