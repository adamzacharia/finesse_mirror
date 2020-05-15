"""Kat script isolator component generator unit tests."""

from finesse.components import Isolator


def test_isolator_canonical__default_params(generator):
    """Test dumped canonical kat script for isolators, with default parameters."""
    assert generator.element_script(Isolator("isol1")) == ["isolator isol1"]


def test_isolator_canonical__default_params__full(generator):
    """Test dumped canonical kat script for isolators, with default parameters, in archival mode."""
    assert generator.element_script(Isolator("isol1"), full=True) == [
        "isolator isol1 S=0.0"
    ]


def test_isolator_canonical__custom_params(generator):
    """Test dumped canonical kat script for isolators, with custom parameters."""
    assert generator.element_script(Isolator("isol1", S=60.0)) == [
        "isolator isol1 S=60.0"
    ]
