"""Model copy unit test fixtures."""

import pytest
from finesse import Model
from finesse.components import Laser, Beamsplitter, Mirror, Cavity
from finesse.detectors import PowerDetector


# FIXME: this fixture should provide a very complicated model, ideally one with every type of
# component.
@pytest.fixture(scope="module")
def complicated_ifo_for_copying():
    """Fixture for constructing a complicated model for testing copy operations."""
    model = Model()
    model.add(
        [
            Laser("L0"),
            Beamsplitter("BS"),
            Mirror("IMX"),
            Mirror("IMY"),
            Mirror("EMX"),
            Mirror("EMY"),
        ]
    )
    model.connect(model.L0.p1, model.BS.p1)
    model.connect(model.BS.p2, model.IMY.p1, L=1)
    model.connect(model.IMY.p2, model.EMY.p1, L=1)
    model.connect(model.BS.p3, model.IMX.p1, L=1)
    model.connect(model.IMX.p2, model.EMX.p1, L=1)
    model.add(Cavity("cav_y", model.IMY.p2.o, model.IMY.p2.i))
    model.add(Cavity("cav_x", model.IMX.p2.o, model.IMX.p2.i))
    model.add(PowerDetector("AS", model.BS.p4.o))

    # TODO: yield the models before and after applying an analysis - see #51.
    return model
