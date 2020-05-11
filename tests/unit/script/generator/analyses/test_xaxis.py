"""Kat script xaxis analysis generator unit tests."""

from finesse.analysis.actions import Xaxis


def test_analysis_canonical__default_params(generator, analysis_model):
    """Test dumped canonical kat script for xaxis analysis, with default parameters."""
    analysis_model.analysis = Xaxis("m1.phi", "lin", 0, 90, 100)
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis")'
    ]


def test_analysis_canonical__custom_params(generator, analysis_model):
    """Test dumped canonical kat script for xaxis analysis, with custom parameters."""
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
    assert generator.analysis_script(analysis_model.analysis) == [
        'analysis xaxis ("m1.phi" lin 0 90 100 offset=true '
        'pre_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'post_step=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'on_complete=xaxis ("m1.phi" lin 0 90 100 offset=false name="xaxis") '
        'name="myxaxis")'
    ]
