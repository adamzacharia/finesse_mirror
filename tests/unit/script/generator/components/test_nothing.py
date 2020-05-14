"""Kat script nothing component generator unit tests."""

import pytest
from finesse.components import Nothing


# No optional parameters to test!
@pytest.mark.xfail(reason="No parser support for nothing component yet.")
def test_nothing_canonical__default_params(generator):
    """Test dumped canonical kat script for nothing, with default parameters."""
    assert generator.element_script(Nothing("nothing1")) == ["nothing nothing1"]


@pytest.mark.xfail(reason="No parser support for nothing component yet.")
def test_nothing_canonical__default_params__full(generator):
    """Test dumped canonical kat script for nothing, with default parameters, in archival mode."""
    assert generator.element_script(Nothing("nothing1"), full=True) == [
        "nothing nothing1"
    ]
