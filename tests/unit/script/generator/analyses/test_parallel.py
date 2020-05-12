"""Kat script parallel analysis generator unit tests."""

from finesse.analysis.actions import Parallel, Xaxis


def test_parallel_analysis__one_child(generator, analysis_model):
    """Test dumped canonical kat script for a parallel analysis, with one child."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis parallel (xaxis ("m1.phi" lin 0 90 100 offset=true '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'name="myxaxis"))'
    ]


def test_parallel_analysis__two_children(generator, analysis_model):
    """Test dumped canonical kat script for a parallel analysis, with two children."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis parallel (xaxis ("m1.phi" lin 0 90 100 offset=true '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis1") '
        'xaxis ("m2.phi" lin 90 0 100 offset=true '
        'pre_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis2"))'
    ]


def test_parallel_analysis__nested(generator, analysis_model):
    """Test dumped canonical kat script for a parallel analysis, with nested children."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis parallel (xaxis ("m1.phi" lin 0 90 100 offset=true '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis1") '
        'parallel (xaxis ("m2.phi" lin 90 0 200 offset=true '
        'pre_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis2") '
        'xaxis ("m3.phi" lin 180 90 300 offset=true '
        'pre_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis3")))'
    ]
