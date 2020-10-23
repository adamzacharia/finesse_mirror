"""Kat script photodiode component generator unit tests."""

import pytest
from finesse.components import Photodiode, Mirror


@pytest.fixture
def photodiode_model(model):
    """Model with a node to attach a photodiode to."""
    model.add(Mirror("m1", R=0.99, T=0.01))
    return model


def test_photodiode_canonical__default_params(generator):
    """Test dumped canonical kat script for photodiodes, with default parameters."""
    assert generator.element_script(Photodiode("pd1")) == "signaldiode pd1"


def test_photodiode_canonical__default_params__full(generator):
    """Test dumped canonical kat script for photodiodes, with default parameters, in archival \
    mode."""
    assert (
        generator.element_script(Photodiode("pd1"), full=True)
        == "signaldiode pd1 optical_node=none qeff=1"
    )


def test_photodiode_canonical__custom_params(generator, photodiode_model):
    """Test dumped canonical kat script for photodiodes, with custom parameters."""
    assert (
        generator.element_script(
            Photodiode("pd1", optical_node=photodiode_model.m1.p2.o, qeff=0.95)
        )
        == "signaldiode pd1 optical_node=m1.p2.o qeff=0.95"
    )
