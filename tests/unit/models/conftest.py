# pylint: disable=no-member

"""Model unit test fixtures."""

import pytest
from finesse.components import Beamsplitter, Laser, Mirror, Cavity
from finesse.detectors import PowerDetector


@pytest.fixture
def fabry_perot(model):
    """Fixture for constructing a Fabry-Perot cavity."""
    model.add([Laser("L0"), Mirror("ITM"), Mirror("ETM")])
    model.connect(model.L0.p1, model.ITM.p1)
    model.connect(model.ITM.p2, model.ETM.p1, L=1)
    model.add(Cavity("cav", model.ITM.p2.o, model.ITM.p2.i))
    model.add(PowerDetector("REFL", model.ITM.p1.o))

    return model


@pytest.fixture
def simple_michelson(model):
    """Fixture for constructing a simple Michelson interferometer."""
    model.add([Laser("L0"), Beamsplitter("BS"), Mirror("MX"), Mirror("MY")])
    model.connect(model.L0.p1, model.BS.p1)
    model.connect(model.BS.p2, model.MY.p1, L=1)
    model.connect(model.BS.p3, model.MX.p1, L=1)
    model.add(PowerDetector("AS", model.BS.p4.o))

    return model


@pytest.fixture
def fabry_perot_michelson(model):
    """Fixture for constructing a Fabry-Perot Michelson interferometer."""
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

    return model
