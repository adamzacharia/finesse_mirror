"""Kat script modulator component generator unit tests."""

from finesse.components import Modulator


def test_modulator_canonical__default_params(generator):
    """Test dumped canonical kat script for modulators, with default parameters."""
    assert (
        generator.element_script(
            # f and midx are required.
            Modulator("mod1", f=10e6, midx=0.3)
        )
        == "modulator mod1 f=10000000.0 midx=0.3"
    )


def test_modulator_canonical__default_params__full(generator):
    """Test dumped canonical kat script for modulators, with default parameters, in archival \
    mode."""
    assert (
        generator.element_script(
            # f and midx are required.
            Modulator("mod1", f=10e6, midx=0.3),
            full=True,
        )
        == "modulator mod1 f=10000000.0 midx=0.3 order=1 mod_type=pm phase=0 positive_only=false"
    )


def test_modulator_canonical__custom_params(generator):
    """Test dumped canonical kat script for modulators, with custom parameters."""
    assert generator.element_script(
        Modulator(
            "mod1",
            f=10e6,
            midx=0.3,
            order=1,
            mod_type="am",
            phase=180,
            positive_only=True,
        )
    ) == (
        # No `order` is dumped because it's 1 by default and can't be anything else (amplitude
        # modulator).
        "modulator mod1 f=10000000.0 midx=0.3 mod_type=am phase=180 positive_only=true"
    )
