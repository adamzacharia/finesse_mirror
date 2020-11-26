"""Kat file generator custom analysis tests."""

from finesse.components import Mirror
from finesse.script.generator import KatGenerator


def test_custom_analysis_registration(model, mock_katspec_instance, custom_analysis):
    """Test that registering a custom analysis works."""
    mock_katspec_instance.register_analysis("custom_analysis", custom_analysis)
    # NOTE: don't use a fixture for generator; instantiate it again here so it uses the mock KatSpec
    # instance.
    generator = KatGenerator()

    model.add(Mirror("m1"))

    model.analysis = custom_analysis(model.m1.T.ref, "lin", 0, 90, 1000)
    assert """custom_analysis (
    &m1.T
    lin
    0
    90
    1000
)""" in generator.dump(
        model
    )

    assert """custom_analysis (
    &m1.T
    lin
    0
    90
    1000
    offset=false
    pre_step=none
    post_step=none
    on_complete=none
)""" in generator.dump(
        model, full=True
    )
