"""Kat script parallel analysis generator unit tests."""

import pytest
from finesse.analysis.actions import Parallel, Xaxis


@pytest.fixture(scope="module")
def parallel_analysis__one_child(analysis_model):
    """Parallel action fixture with one child action."""
    analysis_model.analysis = Parallel(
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
def parallel_analysis__two_children(analysis_model):
    """Parallel action fixture with two child actions."""
    analysis_model.analysis = Parallel(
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
def parallel_analysis__nested(analysis_model):
    """Parallel action fixture with nested child actions."""
    analysis_model.analysis = Parallel(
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
        Parallel(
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


def test_parallel_analysis__one_child(generator, parallel_analysis__one_child):
    """Test dumped canonical kat script for a parallel analysis, with one child."""

    assert (
        generator.analysis_script(parallel_analysis__one_child.analysis)
        == """analysis parallel (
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


def test_parallel_analysis__one_child__full(generator, parallel_analysis__one_child):
    """Test dumped canonical kat script for a parallel analysis, with one child, in archival \
    mode."""
    assert (
        generator.analysis_script(parallel_analysis__one_child.analysis, full=True)
        == """analysis parallel (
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


def test_parallel_analysis__two_children(generator, parallel_analysis__two_children):
    """Test dumped canonical kat script for a parallel analysis, with two children."""
    assert (
        generator.analysis_script(parallel_analysis__two_children.analysis)
        == """analysis parallel (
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


def test_parallel_analysis__two_children__full(
    generator, parallel_analysis__two_children
):
    """Test dumped canonical kat script for a parallel analysis, with two children, in archival \
    mode."""
    assert (
        generator.analysis_script(parallel_analysis__two_children.analysis, full=True)
        == """analysis parallel (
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


def test_parallel_analysis__nested(generator, parallel_analysis__nested):
    """Test dumped canonical kat script for a parallel analysis, with nested children."""
    assert (
        generator.analysis_script(parallel_analysis__nested.analysis)
        == """analysis parallel (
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
    parallel (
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


def test_parallel_analysis__nested__full(generator, parallel_analysis__nested):
    """Test dumped canonical kat script for a parallel analysis, with nested children, in \
    archival mode."""
    assert (
        generator.analysis_script(parallel_analysis__nested.analysis, full=True)
        == """analysis parallel (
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
    parallel (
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
