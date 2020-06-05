"""Kat script x3axis analysis generator unit tests."""

import pytest
from finesse.analysis.actions import X3axis, Xaxis


@pytest.fixture(scope="module")
def x3axis_canonical__default_params(analysis_model):
    """X3axis fixture with default parameters."""
    analysis_model.analysis = X3axis(
        "m1.phi",
        "lin",
        0,
        90,
        100,
        "m2.phi",
        "log",
        100,
        1,
        200,
        "m3.phi",
        "lin",
        300,
        1000,
        300,
    )

    return analysis_model


@pytest.fixture(scope="module")
def x3axis_canonical__custom_params(analysis_model):
    """X3axis fixture with custom parameters."""
    analysis_model.analysis = X3axis(
        "m1.phi",
        "lin",
        0,
        90,
        100,
        "m2.phi",
        "log",
        100,
        1,
        200,
        "m3.phi",
        "lin",
        300,
        1000,
        300,
        offset1=True,
        offset2=False,
        offset3=True,
        name="myx3axis",
        pre_step=Xaxis("m1.phi", "lin", 0, 90, 100),
        post_step=Xaxis("m1.phi", "lin", 0, 90, 100),
        on_complete=Xaxis("m1.phi", "lin", 0, 90, 100),
    )

    return analysis_model


def test_x3axis_canonical__default_params(generator, x3axis_canonical__default_params):
    """Test dumped canonical kat script for x3axis analysis, with default parameters."""
    assert (
        generator.analysis_script(x3axis_canonical__default_params.analysis)
        == """analysis x3axis (
    "m1.phi"
    lin
    0
    90
    100
    "m2.phi"
    log
    100
    1
    200
    "m3.phi"
    lin
    300
    1000
    300
)"""
    )


def test_x3axis_canonical__default_params__full(
    generator, x3axis_canonical__default_params
):
    """Test dumped canonical kat script for x3axis analysis, with default parameters, in full \
    archival mode."""
    assert (
        generator.analysis_script(x3axis_canonical__default_params.analysis, full=True)
        == """analysis x3axis (
    "m1.phi"
    lin
    0
    90
    100
    "m2.phi"
    log
    100
    1
    200
    "m3.phi"
    lin
    300
    1000
    300
    offset1=false
    offset2=false
    offset3=false
    pre_step=none
    post_step=none
    on_complete=none
    name="x3axis"
)"""
    )


def test_x3axis_canonical__custom_params(generator, x3axis_canonical__custom_params):
    """Test dumped canonical kat script for x3axis analysis, with custom parameters."""
    assert (
        generator.analysis_script(x3axis_canonical__custom_params.analysis)
        == """analysis x3axis (
    "m1.phi"
    lin
    0
    90
    100
    "m2.phi"
    log
    100
    1
    200
    "m3.phi"
    lin
    300
    1000
    300
    offset1=true
    offset3=true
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
    name="myx3axis"
)"""
    )


def test_x3axis_canonical__custom_params__full(
    generator, x3axis_canonical__custom_params
):
    """Test dumped canonical kat script for x3axis analysis, with custom parameters, in full \
    archival mode."""
    assert (
        generator.analysis_script(x3axis_canonical__custom_params.analysis, full=True)
        == """analysis x3axis (
    "m1.phi"
    lin
    0
    90
    100
    "m2.phi"
    log
    100
    1
    200
    "m3.phi"
    lin
    300
    1000
    300
    offset1=true
    offset2=false
    offset3=true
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
    name="myx3axis"
)"""
    )
