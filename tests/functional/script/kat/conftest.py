import pytest
from finesse.script.spec import KatSpec


# Override empty spec with KatSpec.
@pytest.fixture
def spec():
    return KatSpec()
