"""Kat script photodiode component generator unit tests."""

from finesse.components import Photodiode


def test_photodiode_canonical__default_params(generator):
    """Test dumped canonical kat script for photodiodes, with default parameters."""
    assert (
        generator.element_canonical_script(Photodiode("pd1"))
        == "photodiode pd1 ( qeff=1 )"
    )


def test_photodiode_canonical__custom_params(generator):
    """Test dumped canonical kat script for photodiodes, with custom parameters."""
    assert (
        generator.element_canonical_script(Photodiode("pd1", qeff=0.95))
        == "photodiode pd1 ( qeff=0.95 )"
    )
