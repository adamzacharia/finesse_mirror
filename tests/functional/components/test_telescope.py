import pytest
import finesse
import finesse.components
import numpy as np


@pytest.fixture
def telescope_model():
    model = finesse.Model()
    laser1 = model.add(finesse.components.Laser("laser1"))
    telescope = model.add(finesse.components.Telescope("telescope"))
    laser2 = model.add(finesse.components.Laser("laser2"))
    model.link(laser1, telescope, laser2)
    model.modes("even", maxtem=2)
    return model


def test_telescope_fields(telescope_model):
    # ensure fields transmit with a mode-mismatch unperturbed
    model = telescope_model.deepcopy()
    model.laser1.p1.o.q = finesse.BeamParam(w0=0.1, z=0.1)
    model.laser2.p1.o.q = finesse.BeamParam(w0=0.2, z=0.2)
    model.laser2.set_output_field([0, 1, 0], model.homs)

    model.add(finesse.detectors.FieldDetector("E1", model.telescope.p1.o, 0))
    model.add(finesse.detectors.FieldDetector("E2", model.telescope.p2.o, 0))
    out = model.run()

    assert np.allclose(out["E2"], [1, 0, 0])
    assert np.allclose(abs(out["E1"]), [0, 1, 0])


def test_telescope_detect_mismatches(telescope_model):
    model = telescope_model.deepcopy()
    model.laser1.p1.o.q = finesse.BeamParam(w0=0.1, z=0.1)
    model.laser2.p1.o.q = finesse.BeamParam(w0=0.2, z=0.2)
    assert len(model.detect_mismatches()) == 0


def test_telescope_trace_error(telescope_model):
    model = telescope_model.deepcopy()
    model.laser1.p1.o.q = finesse.BeamParam(w0=0.1, z=0.1)

    with pytest.raises(finesse.exceptions.BeamTraceException):
        # missing beam parameters on laser2 side
        model.beam_trace()
