import pytest
from finesse.script.spec import KatSpec
from finesse.script.builder import KatBuilder


@pytest.fixture
def spec():
    return KatSpec()


@pytest.fixture
def builder(spec):
    return KatBuilder(spec=spec)
