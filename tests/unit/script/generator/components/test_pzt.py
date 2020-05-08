"""Kat script PZT component generator unit tests."""

import pytest
from finesse.components import PZT


# No optional parameters to test!
@pytest.mark.skip(reason="No parser support for PZTs yet.")
def test_pzt_canonical__default_params(generator):
    """Test dumped canonical kat script for PZTs, with default parameters."""
    assert generator.element_canonical_script(PZT("pzt1")) == "pzt pzt1 ( )"
