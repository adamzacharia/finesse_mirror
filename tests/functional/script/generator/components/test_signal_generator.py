"""Kat script signal generator component generator unit tests."""

import pytest
from finesse import Model
from finesse.components import SignalGenerator, Beamsplitter


@pytest.fixture
def signal_generator_model():
    """Model with a beamsplitter, not yet with a signal generator applied."""
    model = Model()
    model.add(Beamsplitter("bs1", T=1000e-6, L=0))
    return model


def test_signal_generator_canonical__default_params(generator, signal_generator_model):
    """Test dumped canonical kat script for signal generators, with default parameters."""
    fsig = SignalGenerator("sig1", signal_generator_model.bs1.phase_sig.i)
    signal_generator_model.add(fsig)
    assert generator.element_script(fsig) == "sgen sig1 node=bs1.phase_sig.i"


def test_signal_generator_canonical__default_params__full(
    generator, signal_generator_model
):
    """Test dumped canonical kat script for signal generators, with default parameters, in \
    archival mode."""
    fsig = SignalGenerator("sig1", signal_generator_model.bs1.phase_sig.i)
    signal_generator_model.add(fsig)
    assert (
        generator.element_script(fsig, full=True)
        == "signal_generator sig1 node=bs1.phase_sig.i amplitude=1 phase=0"
    )


def test_signal_generator_canonical__custom_params(generator, signal_generator_model):
    """Test dumped canonical kat script for signal generators, with custom parameters."""
    fsig = SignalGenerator(
        "sig1", signal_generator_model.bs1.phase_sig.i, amplitude=10.5, phase=180,
    )
    signal_generator_model.add(fsig)
    assert (
        generator.element_script(fsig)
        == "sgen sig1 node=bs1.phase_sig.i amplitude=10.5 phase=180"
    )
