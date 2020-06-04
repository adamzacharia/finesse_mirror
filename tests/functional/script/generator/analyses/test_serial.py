"""Kat script serial analysis generator unit tests."""

import pytest
from finesse.analysis.actions import Serial, Xaxis


@pytest.fixture(scope="module")
def serial_analysis__one_child(analysis_model):
    """Serial action fixture with one child action."""
    analysis_model.analysis = Serial(
        Xaxis(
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
    )

    return analysis_model


@pytest.fixture(scope="module")
def serial_analysis__two_children(analysis_model):
    """Serial action fixture with two child actions."""
    analysis_model.analysis = Serial(
        Xaxis(
            "m1.phi",
            "lin",
            0,
            90,
            100,
            offset=True,
            name="myxaxis1",
            pre_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            post_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            on_complete=Xaxis("m1.phi", "lin", 0, 90, 100),
        ),
        Xaxis(
            "m2.phi",
            "lin",
            90,
            0,
            100,
            offset=True,
            name="myxaxis2",
            pre_step=Xaxis("m2.phi", "lin", 0, 90, 100),
            post_step=Xaxis("m2.phi", "lin", 0, 90, 100),
            on_complete=Xaxis("m2.phi", "lin", 0, 90, 100),
        ),
    )

    return analysis_model


@pytest.fixture(scope="module")
def serial_analysis__nested(analysis_model):
    """Serial action fixture with nested child actions."""
    analysis_model.analysis = Serial(
        Xaxis(
            "m1.phi",
            "lin",
            0,
            90,
            100,
            offset=True,
            name="myxaxis1",
            pre_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            post_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            on_complete=Xaxis("m1.phi", "lin", 0, 90, 100),
        ),
        Serial(
            Xaxis(
                "m2.phi",
                "lin",
                90,
                0,
                200,
                offset=True,
                name="myxaxis2",
                pre_step=Xaxis("m2.phi", "lin", 0, 90, 100),
                post_step=Xaxis("m2.phi", "lin", 0, 90, 100),
                on_complete=Xaxis("m2.phi", "lin", 0, 90, 100),
            ),
            Xaxis(
                "m3.phi",
                "lin",
                180,
                90,
                300,
                offset=True,
                name="myxaxis3",
                pre_step=Xaxis("m2.phi", "lin", 0, 90, 100),
                post_step=Xaxis("m2.phi", "lin", 0, 90, 100),
                on_complete=Xaxis("m2.phi", "lin", 0, 90, 100),
            ),
        ),
    )

    return analysis_model


def test_serial_analysis__one_child(generator, serial_analysis__one_child):
    """Test dumped canonical kat script for a serial analysis, with one child."""
    assert (
        generator.analysis_script(serial_analysis__one_child.analysis)
        == """analysis serial (
    xaxis (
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
    )
)"""
    )


def test_serial_analysis__one_child__full(generator, serial_analysis__one_child):
    """Test dumped canonical kat script for a serial analysis, with one child, in full archival \
    mode."""
    assert (
        generator.analysis_script(serial_analysis__one_child.analysis, full=True)
        == """analysis serial (
    xaxis (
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
    )
)"""
    )


def test_serial_analysis__two_children(generator, serial_analysis__two_children):
    """Test dumped canonical kat script for a serial analysis, with two children."""
    assert (
        generator.analysis_script(serial_analysis__two_children.analysis)
        == """analysis serial (
    xaxis (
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
        name="myxaxis1"
    )
    xaxis (
        "m2.phi"
        lin
        90
        0
        100
        offset=true
        pre_step=xaxis (
            "m2.phi"
            lin
            0
            90
            100
        )
        post_step=xaxis (
            "m2.phi"
            lin
            0
            90
            100
        )
        on_complete=xaxis (
            "m2.phi"
            lin
            0
            90
            100
        )
        name="myxaxis2"
    )
)"""
    )


def test_serial_analysis__two_children__full(generator, serial_analysis__two_children):
    """Test dumped canonical kat script for a serial analysis, with two children, in full archival \
    mode."""
    assert (
        generator.analysis_script(serial_analysis__two_children.analysis, full=True)
        == """analysis serial (
    xaxis (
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
        name="myxaxis1"
    )
    xaxis (
        "m2.phi"
        lin
        90
        0
        100
        offset=true
        pre_step=xaxis (
            "m2.phi"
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
            "m2.phi"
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
            "m2.phi"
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
        name="myxaxis2"
    )
)"""
    )


def test_serial_analysis__nested(generator, serial_analysis__nested):
    """Test dumped canonical kat script for a serial analysis, with nested children."""
    assert (
        generator.analysis_script(serial_analysis__nested.analysis)
        == """analysis serial (
    xaxis (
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
        name="myxaxis1"
    )
    serial (
        xaxis (
            "m2.phi"
            lin
            90
            0
            200
            offset=true
            pre_step=xaxis (
                "m2.phi"
                lin
                0
                90
                100
            )
            post_step=xaxis (
                "m2.phi"
                lin
                0
                90
                100
            )
            on_complete=xaxis (
                "m2.phi"
                lin
                0
                90
                100
            )
            name="myxaxis2"
        )
        xaxis (
            "m3.phi"
            lin
            180
            90
            300
            offset=true
            pre_step=xaxis (
                "m2.phi"
                lin
                0
                90
                100
            )
            post_step=xaxis (
                "m2.phi"
                lin
                0
                90
                100
            )
            on_complete=xaxis (
                "m2.phi"
                lin
                0
                90
                100
            )
            name="myxaxis3"
        )
    )
)"""
    )


def test_serial_analysis__nested__full(generator, serial_analysis__nested):
    """Test dumped canonical kat script for a serial analysis, with nested children, in full \
    archival mode."""
    assert (
        generator.analysis_script(serial_analysis__nested.analysis, full=True)
        == """analysis serial (
    xaxis (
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
        name="myxaxis1"
    )
    serial (
        xaxis (
            "m2.phi"
            lin
            90
            0
            200
            offset=true
            pre_step=xaxis (
                "m2.phi"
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
                "m2.phi"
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
                "m2.phi"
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
            name="myxaxis2"
        )
        xaxis (
            "m3.phi"
            lin
            180
            90
            300
            offset=true
            pre_step=xaxis (
                "m2.phi"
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
                "m2.phi"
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
                "m2.phi"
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
            name="myxaxis3"
        )
    )
)"""
    )
