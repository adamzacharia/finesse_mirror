import pytest
from finesse.script.compiler import KatCompiler


@pytest.fixture
def compiler(spec):
    return KatCompiler(spec=spec)
