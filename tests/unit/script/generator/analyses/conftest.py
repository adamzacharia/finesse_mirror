import pytest
from finesse import Model
from finesse.components import Mirror


@pytest.fixture(scope="module")
def analysis_model():
    """Model to use for analysis tests."""
    model = Model()
    model.add(Mirror("m1", T=1000e-6, L=0))
    model.add(Mirror("m2", T=500e-6, L=0))
    model.add(Mirror("m3", T=100e-6, L=0))
    return model
