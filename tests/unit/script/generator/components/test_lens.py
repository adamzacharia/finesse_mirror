"""Kat script lens component generator unit tests."""

from finesse.components import Lens


def test_lens_canonical__default_params(generator):
    """Test dumped canonical kat script for lenses, with default parameters."""
    assert generator.element_script(Lens("lens1")) == ["lens lens1"]


def test_lens_canonical__default_params__full(generator):
    """Test dumped canonical kat script for lenses, with default parameters, in archival mode."""
    assert generator.element_script(Lens("lens1"), full=True) == ["lens lens1 f=inf"]


def test_lens_canonical__custom_params(generator):
    """Test dumped canonical kat script for lenses, with custom parameters."""
    assert generator.element_script(Lens("lens1", f=1750.5)) == ["lens lens1 f=1750.5"]
