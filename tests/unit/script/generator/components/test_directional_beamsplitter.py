"""Kat script directional beamsplitter component generator unit tests."""

from finesse.components import DirectionalBeamsplitter


# No optional parameters to test!
def test_directional_beamsplitter_canonical__default_params(generator):
    """Test dumped canonical kat script for directional beamsplitters, with default parameters."""
    assert (
        generator.element_script(DirectionalBeamsplitter("dbs1"))
        == "directional_beam_splitter dbs1"
    )


def test_directional_beamsplitter_canonical__default_params__full(generator):
    """Test dumped canonical kat script for directional beamsplitters, with default parameters, \
    in archival mode."""
    assert (
        generator.element_script(DirectionalBeamsplitter("dbs1"), full=True)
        == "directional_beam_splitter dbs1"
    )
