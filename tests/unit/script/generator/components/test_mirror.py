"""Kat script mirror component generator unit tests."""

from finesse.components import Mirror


def test_mirror_canonical__default_params(generator):
    """Test dumped canonical kat script for mirrors, with default parameters."""
    # Mirrors have default values of None but these get set to other values in the constructor.
    assert generator.element_script(Mirror("m1")) == "mirror m1 R=0.5 T=0.5 L=0.0"


def test_mirror_canonical__default_params__full(generator):
    """Test dumped canonical kat script for mirrors, with default parameters, in archival mode."""
    assert (
        generator.element_script(Mirror("m1"), full=True)
        == "mirror m1 R=0.5 T=0.5 L=0.0 phi=0 Rc=inf xbeta=0 ybeta=0 mass=inf signal_gain=1e-09"
    )


def test_laser_canonical__custom_params(generator):
    """Test dumped canonical kat script for lasers, with custom parameters."""
    assert (
        generator.element_script(
            Mirror(
                "m1",
                R=0.95,
                T=0.04,
                L=0.01,
                phi=90,
                Rc=(10, 11),
                xbeta=0.1,
                ybeta=0.2,
                mass=40,
                signal_gain=1e-6,
            )
        )
        == "mirror m1 R=0.95 T=0.04 L=0.01 phi=90 Rc=[10, 11] xbeta=0.1 ybeta=0.2 mass=40 signal_gain=1e-06"
    )
