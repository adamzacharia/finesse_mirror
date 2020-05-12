"""Kat script x2axis analysis generator unit tests."""

from finesse.analysis.actions import X2axis, Xaxis


def test_analysis_canonical__default_params(generator, analysis_model):
    """Test dumped canonical kat script for x2axis analysis, with default parameters."""
    analysis_model.analysis = X2axis(
        "m1.phi", "lin", 0, 90, 100, "m2.phi", "log", 100, 1, 200,
    )
    assert generator.analysis_script(analysis_model.analysis) == [
        "analysis x2axis ("
        '"m1.phi" lin 0 90 100 "m2.phi" log 100 1 200 offset1=false offset2=false '
        'name="x2axis")'
    ]


def test_analysis_canonical__custom_params(generator, analysis_model):
    """Test dumped canonical kat script for x2axis analysis, with custom parameters."""
    analysis_model.analysis = X2axis(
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
        offset1=True,
        offset2=False,
        name="myx2axis",
        pre_step=Xaxis("m1.phi", "lin", 0, 90, 100),
        post_step=Xaxis("m1.phi", "lin", 0, 90, 100),
        on_complete=Xaxis("m1.phi", "lin", 0, 90, 100),
    )
    assert generator.analysis_script(analysis_model.analysis) == [
        "analysis x2axis ("
        '"m1.phi" lin 0 90 100 "m2.phi" log 100 1 200 offset1=true offset2=false '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'name="myx2axis")'
    ]
