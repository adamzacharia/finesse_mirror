"""Kat script xaxis analysis generator unit tests."""

import pytest
from finesse.analysis.actions import Xaxis


@pytest.fixture(scope="module")
def xaxis_canonical__default_params(analysis_model):
    """Xaxis fixture with default parameters."""
    analysis_model.analysis = Xaxis("m1.phi", "lin", 0, 90, 100)

    return analysis_model


@pytest.fixture(scope="module")
def xaxis_canonical__custom_params(analysis_model):
    """Xaxis fixture with custom parameters."""
    analysis_model.analysis = Xaxis(
        "m1.phi",
        "lin",
        0,
        90,
        100,
        offset=True,
        name="myxaxis",
        pre_step=Xaxis("m1.phi", "lin", 0, 90, 100),
        post_step=Xaxis("m1.phi", "lin", 0, 90, 100),
        on_complete=Xaxis("m1.phi", "lin", 0, 90, 100),
    )

    return analysis_model


def test_xaxis_canonical__default_params(generator, xaxis_canonical__default_params):
    """Test dumped canonical kat script for xaxis analysis, with default parameters."""
    assert (
        generator.analysis_script(xaxis_canonical__default_params.analysis)
        == """analysis xaxis (
    "m1.phi"
    lin
    0
    90
    100
)"""
    )


def test_xaxis_canonical__default_params__full(
    generator, xaxis_canonical__default_params
):
    """Test dumped canonical kat script for xaxis analysis, with default parameters, in full \
    archival mode."""
    assert (
        generator.analysis_script(xaxis_canonical__default_params.analysis, full=True)
        == """analysis xaxis (
    "m1.phi"
    lin
    0
    90
    100
    offset=false
    pre_step=none
    post_step=none
    on_complete=none
    name="xaxis"
)"""
    )


def test_xaxis_canonical__custom_params(generator, xaxis_canonical__custom_params):
    """Test dumped canonical kat script for xaxis analysis, with custom parameters."""
    assert (
        generator.analysis_script(xaxis_canonical__custom_params.analysis)
        == """analysis xaxis (
    "m1.phi"
    lin
    0
    90
    100
    offset=true
    pre_step=xaxis (
        "m1.phi"
        lin
        0
        90
        100
    )
    post_step=xaxis (
        "m1.phi"
        lin
        0
        90
        100
    )
    on_complete=xaxis (
        "m1.phi"
        lin
        0
        90
        100
    )
    name="myxaxis"
)"""
    )


def test_xaxis_canonical__custom_params__full(
    generator, xaxis_canonical__custom_params
):
    """Test dumped canonical kat script for xaxis analysis, with custom parameters, in full \
    archival mode."""
    assert (
        generator.analysis_script(xaxis_canonical__custom_params.analysis, full=True)
        == """analysis xaxis (
    "m1.phi"
    lin
    0
    90
    100
    offset=true
    pre_step=xaxis (
        "m1.phi"
        lin
        0
        90
        100
        offset=false
        pre_step=none
        post_step=none
        on_complete=none
        name="xaxis"
    )
    post_step=xaxis (
        "m1.phi"
        lin
        0
        90
        100
        offset=false
        pre_step=none
        post_step=none
        on_complete=none
        name="xaxis"
    )
    on_complete=xaxis (
        "m1.phi"
        lin
        0
        90
        100
        offset=false
        pre_step=none
        post_step=none
        on_complete=none
        name="xaxis"
    )
    name="myxaxis"
)"""
    )
