"""Kat script gauss component generator unit tests."""

import pytest
from finesse import Model
from finesse.components import Laser
from finesse.gaussian import Gauss


@pytest.fixture
def gauss_model():
    """Model with a laser."""
    model = Model()
    model.add(Laser("L0"))
    return model


def test_gauss_canonical__default_params(generator, gauss_model):
    """Test dumped canonical kat script for gauss components, with default parameters."""
    gauss = Gauss("gL0", gauss_model.L0.p1.o, w0=1e-3, z=0)
    gauss_model.add(gauss)
    assert generator.element_script(gauss) == "gauss gL0 node=L0.p1.o w0=0.001 z=0"


def test_gauss_canonical__default_params__full(generator, gauss_model):
    """Test dumped canonical kat script for gauss components, with default parameters, in archival \
    mode."""
    gauss = Gauss("gL0", gauss_model.L0.p1.o, w0=1e-3, z=0)
    gauss_model.add(gauss)
    assert (
        generator.element_script(gauss, full=True)
        == "gauss gL0 node=L0.p1.o w0=0.001 z=0"
    )


def test_gauss_canonical__custom_params(generator, gauss_model):
    """Test dumped canonical kat script for gauss components, with custom parameters."""
    gauss = Gauss("gL0", gauss_model.L0.p1.o, wx=1e-3, Rcx=1e3, wy=1.1e-3, Rcy=1.1e3)
    gauss_model.add(gauss)
    assert (
        generator.element_script(gauss, full=True)
        == "gauss gL0 node=L0.p1.o wx=0.001 Rcx=1000.0 wy=0.0011 Rcy=1100.0"
    )
