import pytest
from finesse import Model
from finesse.components import Mirror


@pytest.fixture
def analysis_model():
    """Model with a beam splitter."""
    model = Model()
    model.add(Mirror("m1", T=1000e-6, L=0))
    return model
