"""Kat script beamsplitter component generator unit tests."""

from finesse.components import Beamsplitter


def test_beamsplitter_canonical__default_params(generator):
    """Test dumped canonical kat script for beamsplitters, with default parameters."""
    # Beam splitters have default values of None but these get set to other values in the
    # constructor.
    assert (
        generator.element_script(Beamsplitter("bs1"))
        == "beam_splitter bs1 R=0.5 T=0.5 L=0.0"
    )


def test_beamsplitter_canonical__default_params__full(generator):
    """Test dumped canonical kat script for beamsplitters, with default parameters, in archival \
    mode."""
    assert (
        generator.element_script(Beamsplitter("bs1"), full=True)
        == "beam_splitter bs1 R=0.5 T=0.5 L=0.0 phi=0 alpha=0 Rc=inf xbeta=0 ybeta=0 mass=inf signal_gain=1e-09"
    )


def test_beamsplitter_canonical__custom_params(generator):
    """Test dumped canonical kat script for beamsplitters, with custom parameters."""
    assert (
        generator.element_script(
            Beamsplitter(
                "bs1",
                R=0.95,
                T=0.04,
                L=0.01,
                phi=90,
                alpha=45,
                Rc=(10, 11),
                xbeta=0.1,
                ybeta=0.2,
                mass=40,
                signal_gain=1e-6,
            )
        )
        == "beam_splitter bs1 R=0.95 T=0.04 L=0.01 phi=90 alpha=45 Rc=[10, 11] xbeta=0.1 ybeta=0.2 mass=40 signal_gain=1e-06"
    )
