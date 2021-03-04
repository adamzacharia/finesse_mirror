"""Kat script series analysis generator unit tests."""

import pytest
from finesse.analysis.actions import Series, Xaxis


@pytest.fixture(scope="module")
def series_analysis__one_child(analysis_model):
    """Series action fixture with one child action."""
    analysis_model.analysis = Series(
        Xaxis(
            "m1.phi",
            "lin",
            0,
            90,
            100,
            relative=True,
            name="myxaxis",
            pre_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            post_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            on_complete=Xaxis("m1.phi", "lin", 0, 90, 100),
        )
    )

    return analysis_model


@pytest.fixture(scope="module")
def series_analysis__two_children(analysis_model):
    """Series action fixture with two child actions."""
    analysis_model.analysis = Series(
        Xaxis(
            "m1.phi",
            "lin",
            0,
            90,
            100,
            relative=True,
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
            relative=True,
            name="myxaxis2",
            pre_step=Xaxis("m2.phi", "lin", 0, 90, 100),
            post_step=Xaxis("m2.phi", "lin", 0, 90, 100),
            on_complete=Xaxis("m2.phi", "lin", 0, 90, 100),
        ),
    )

    return analysis_model


@pytest.fixture(scope="module")
def series_analysis__nested(analysis_model):
    """Series action fixture with nested child actions."""
    analysis_model.analysis = Series(
        Xaxis(
            "m1.phi",
            "lin",
            0,
            90,
            100,
            relative=True,
            name="myxaxis1",
            pre_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            post_step=Xaxis("m1.phi", "lin", 0, 90, 100),
            on_complete=Xaxis("m1.phi", "lin", 0, 90, 100),
        ),
        Series(
            Xaxis(
                "m2.phi",
                "lin",
                90,
                0,
                200,
                relative=True,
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
                relative=True,
                name="myxaxis3",
                pre_step=Xaxis("m2.phi", "lin", 0, 90, 100),
                post_step=Xaxis("m2.phi", "lin", 0, 90, 100),
                on_complete=Xaxis("m2.phi", "lin", 0, 90, 100),
            ),
        ),
    )

    return analysis_model


def test_series_analysis__one_child(generator, series_analysis__one_child):
    """Test dumped canonical kat script for a series analysis, with one child."""
    assert (
        generator.analysis_script(series_analysis__one_child.analysis)
        == """series (
    xaxis (
        "m1.phi"
        lin
        0
        90
        100
        relative=true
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


def test_series_analysis__one_child__full(generator, series_analysis__one_child):
    """Test dumped canonical kat script for a series analysis, with one child, in full archival \
    mode."""
    assert (
        generator.analysis_script(series_analysis__one_child.analysis, full=True)
        == """series (
    xaxis (
        "m1.phi"
        lin
        0
        90
        100
        relative=true
        pre_step=xaxis (
            "m1.phi"
            lin
            0
            90
            100
            relative=false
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
            relative=false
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
            relative=false
            pre_step=none
            post_step=none
            on_complete=none
            name="xaxis"
        )
        name="myxaxis"
    )
)"""
    )


def test_series_analysis__two_children(generator, series_analysis__two_children):
    """Test dumped canonical kat script for a series analysis, with two children."""
    assert (
        generator.analysis_script(series_analysis__two_children.analysis)
        == """series (
    xaxis (
        "m1.phi"
        lin
        0
        90
        100
        relative=true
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
        relative=true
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


def test_series_analysis__two_children__full(generator, series_analysis__two_children):
    """Test dumped canonical kat script for a series analysis, with two children, in full archival \
    mode."""
    assert (
        generator.analysis_script(series_analysis__two_children.analysis, full=True)
        == """series (
    xaxis (
        "m1.phi"
        lin
        0
        90
        100
        relative=true
        pre_step=xaxis (
            "m1.phi"
            lin
            0
            90
            100
            relative=false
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
            relative=false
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
            relative=false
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
        relative=true
        pre_step=xaxis (
            "m2.phi"
            lin
            0
            90
            100
            relative=false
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
            relative=false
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
            relative=false
            pre_step=none
            post_step=none
            on_complete=none
            name="xaxis"
        )
        name="myxaxis2"
    )
)"""
    )


def test_series_analysis__nested(generator, series_analysis__nested):
    """Test dumped canonical kat script for a series analysis, with nested children."""
    assert (
        generator.analysis_script(series_analysis__nested.analysis)
        == """series (
    xaxis (
        "m1.phi"
        lin
        0
        90
        100
        relative=true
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
    series (
        xaxis (
            "m2.phi"
            lin
            90
            0
            200
            relative=true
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
            relative=true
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


def test_series_analysis__nested__full(generator, series_analysis__nested):
    """Test dumped canonical kat script for a series analysis, with nested children, in full \
    archival mode."""
    assert (
        generator.analysis_script(series_analysis__nested.analysis, full=True)
        == """series (
    xaxis (
        "m1.phi"
        lin
        0
        90
        100
        relative=true
        pre_step=xaxis (
            "m1.phi"
            lin
            0
            90
            100
            relative=false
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
            relative=false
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
            relative=false
            pre_step=none
            post_step=none
            on_complete=none
            name="xaxis"
        )
        name="myxaxis1"
    )
    series (
        xaxis (
            "m2.phi"
            lin
            90
            0
            200
            relative=true
            pre_step=xaxis (
                "m2.phi"
                lin
                0
                90
                100
                relative=false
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
                relative=false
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
                relative=false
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
            relative=true
            pre_step=xaxis (
                "m2.phi"
                lin
                0
                90
                100
                relative=false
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
                relative=false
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
                relative=false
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
