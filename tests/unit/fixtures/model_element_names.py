"""Valid and invalid model element names."""

import pytest
from ... import Faker


@pytest.fixture(params=(1000, 2000) * 10)
def non_ascii_names(request):
    fake = Faker()
    yield fake.lexify("?" * 10, letters=[str(chr(x)) for x in range(request.param)])
