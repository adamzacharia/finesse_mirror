"""Kat script laser component generator unit tests."""

from finesse.components import Laser


def test_laser_canonical__default_params(generator):
    """Test dumped canonical kat script for lasers, with default parameters."""
    assert generator.element_script(Laser("l1")) == "laser l1"


def test_laser_canonical__default_params__full(generator):
    """Test dumped canonical kat script for lasers, with default parameters, in archival mode."""
    assert (
        generator.element_script(Laser("l1"), full=True) == "laser l1 P=1 f=0 phase=0"
    )


def test_laser_canonical__custom_params(generator):
    """Test dumped canonical kat script for lasers, with custom parameters."""
    assert (
        generator.element_script(Laser("l1", P=500.0, f=10e6, phase=180))
        == "laser l1 P=500.0 f=10000000.0 phase=180"
    )
