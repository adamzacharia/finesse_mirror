"""Surface unit tests."""

import pytest
import numpy as np
from finesse.components import Mirror, Beamsplitter

SURFACES = (Mirror, Beamsplitter)


def test_rtl():
    """Test R, T and L are correctly set by the surface constructor."""
    rtl_data = dict(R=0.9, T=0.09, L=0.01)

    for component in SURFACES:
        obj = component("cmp1", **rtl_data)
        assert float(obj.R) == rtl_data["R"]
        assert float(obj.T) == rtl_data["T"]
        assert float(obj.L) == rtl_data["L"]


@pytest.mark.skip(
    reason="May need to be moved to integration test on BaseAnaylsis - see #34"
)
def test_rtl__two_from_three():
    """Test that the constructor correctly forces R+T+L = 1 from provided pairs of R, T, L."""

    def _do_two_from_three_test(specified_params, other_param_name):
        for component in SURFACES:
            obj = component("cmp1", **specified_params)
            assert float(getattr(obj, other_param_name)) == rtl_data[other_param_name]

    rtl_data = dict(R=0.9, T=0.09, L=0.01)
    keys = list(rtl_data)

    data1 = dict(rtl_data)
    del data1[keys[0]]
    _do_two_from_three_test(data1, keys[0])

    data1 = dict(rtl_data)
    del data1[keys[1]]
    _do_two_from_three_test(data1, keys[1])

    data1 = dict(rtl_data)
    del data1[keys[2]]
    _do_two_from_three_test(data1, keys[2])


@pytest.mark.skip(
    reason="May need to be moved to integration test on BaseAnaylsis - see #34"
)
def test_rtl__negative_invalid():
    """Test that R, T and L cannot be negative."""
    for component in SURFACES:
        with pytest.raises(ValueError):
            component("cmp1", R=-1, T=0.5, L=0.5)
        with pytest.raises(ValueError):
            component("cmp1", R=0.5, T=-0.5, L=1)
        with pytest.raises(ValueError):
            component("cmp1", R=0.5, T=0.7, L=-0.2)
        with pytest.raises(ValueError):
            component("cmp1", R=-1, T=-1, L=-1)


@pytest.mark.skip(
    reason="May need to be moved to integration test on BaseAnaylsis - see #34"
)
def test_rc__zero_invalid():
    """Test that radius of curvature cannot be 0."""
    for component in SURFACES:
        with pytest.raises(ValueError):
            component(name="cmp1", R=0.5, T=0.5, Rc=0)


@pytest.mark.skip(
    reason="May need to be moved to integration test on BaseAnaylsis - see #34"
)
def test_mass__negative_invalid():
    """Test that mass cannot be negative."""
    for component in SURFACES:
        with pytest.raises(ValueError):
            component(name="cmp1", R=0.5, T=0.5, mass=-1)
        with pytest.raises(ValueError):
            component(name="cmp1", R=0.5, T=0.5, mass=-314.15)
        with pytest.raises(ValueError):
            component(name="cmp1", R=0.5, T=0.5, mass=float("-inf"))
        with pytest.raises(ValueError):
            component(name="cmp1", R=0.5, T=0.5, mass=-np.inf)
