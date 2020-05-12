"""Kat script serial analysis generator unit tests."""

from finesse.analysis.actions import Serial, Xaxis


def test_serial_analysis__one_child(generator, analysis_model):
    """Test dumped canonical kat script for a serial analysis, with one child."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis serial (xaxis ("m1.phi" lin 0 90 100 offset=true '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'name="myxaxis"))'
    ]


def test_serial_analysis__two_children(generator, analysis_model):
    """Test dumped canonical kat script for a serial analysis, with two children."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis serial (xaxis ("m1.phi" lin 0 90 100 offset=true '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis1") '
        'xaxis ("m2.phi" lin 90 0 100 offset=true '
        'pre_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis2"))'
    ]


def test_serial_analysis__nested(generator, analysis_model):
    """Test dumped canonical kat script for a serial analysis, with nested children."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis serial (xaxis ("m1.phi" lin 0 90 100 offset=true '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis1") '
        'serial (xaxis ("m2.phi" lin 90 0 200 offset=true '
        'pre_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis2") '
        'xaxis ("m3.phi" lin 180 90 300 offset=true '
        'pre_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m2.phi" lin 0 90 100 offset=false name="xaxis") name="myxaxis3")))'
    ]
