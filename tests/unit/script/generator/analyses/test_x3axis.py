"""Kat script x3axis analysis generator unit tests."""

from finesse.analysis.actions import X3axis, Xaxis


def test_analysis_canonical__default_params(generator, analysis_model):
    """Test dumped canonical kat script for x3axis analysis, with default parameters."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        "analysis x3axis ("
        '"m1.phi" lin 0 90 100 '
        '"m2.phi" log 100 1 200 '
        '"m3.phi" lin 300 1000 300 '
        "offset1=false offset2=false offset3=false "
        'name="x3axis")'
    ]


def test_analysis_canonical__custom_params(generator, analysis_model):
    """Test dumped canonical kat script for x3axis analysis, with custom parameters."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        "analysis x3axis ("
        '"m1.phi" lin 0 90 100 '
        '"m2.phi" log 100 1 200 '
        '"m3.phi" lin 300 1000 300 '
        "offset1=true offset2=false offset3=true "
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'name="myx3axis")'
    ]
