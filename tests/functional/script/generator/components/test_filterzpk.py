"""Kat script ZPK filter component generator unit tests."""

import pytest
from finesse.components.electronics import ZPKFilter


@pytest.mark.xfail(reason="No parser support for ZPK filters yet.")
def test_filterzpk_canonical__default_params(generator):
    """Test dumped canonical kat script for ZPK filters, with default parameters."""
    assert (
        generator.element_script(ZPKFilter("filt1", 3, [10, 100], [100, 1000]))
        == "filter_zpk filt1 3 [10, 100] [100, 1000]"
    )


@pytest.mark.xfail(reason="No parser support for ZPK filters yet.")
def test_filterzpk_canonical__default_params__full(generator):
    """Test dumped canonical kat script for ZPK filters, with default parameters, in archival \
    mode."""
    assert (
        generator.element_script(
            ZPKFilter("filt1", 3, [10, 100], [100, 1000]), full=True
        )
        == "filter_zpk filt1 3 [10, 100] [100, 1000]"
    )
