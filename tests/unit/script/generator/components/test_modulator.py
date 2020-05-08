"""Kat script modulator component generator unit tests."""

from finesse.components import Modulator


def test_modulator_canonical__default_params(generator):
    """Test dumped canonical kat script for modulators, with default parameters."""
    assert (
        generator.element_canonical_script(
            # f and midx are required.
            Modulator("mod1", f=10e6, midx=0.3)
        )
        == "modulator mod1 ( f=10000000.0 midx=0.3 order=1 mod_type=pm phase=0 positive_only=0 )"
    )


def test_modulator_canonical__custom_params(generator):
    """Test dumped canonical kat script for modulators, with custom parameters."""
    assert (
        generator.element_canonical_script(
            Modulator(
                "mod1",
                f=10e6,
                midx=0.3,
                order=1,
                mod_type="am",
                phase=180,
                positive_only=True,
            )
        )
        == "modulator mod1 ( f=10000000.0 midx=0.3 order=1 mod_type=am phase=180 positive_only=1 )"
    )
