"""Kat script nothing component generator unit tests."""

import pytest
from finesse.components import Nothing


# No optional parameters to test!
@pytest.mark.skip(reason="No parser support for nothing component yet.")
def test_nothing_canonical__default_params(generator):
    """Test dumped canonical kat script for nothing, with default parameters."""
    assert (
        generator.element_canonical_script(Nothing("nothing1"))
        == "nothing nothing1 (  )"
    )
