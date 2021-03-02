import pytest
from finesse.script.spec import KatSpec
from finesse.script.compiler import KatCompiler


@pytest.fixture
def spec():
    return KatSpec()


@pytest.fixture
def compiler(spec):
    return KatCompiler(spec=spec)
