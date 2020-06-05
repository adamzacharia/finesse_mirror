"""Kat file generator custom action tests."""

from finesse.components import Mirror
from finesse.script.generator import KatGenerator


def test_custom_action_registration(model, mock_katspec_instance, custom_action):
    """Test that registering a custom action works."""
    mock_katspec_instance.register_action("custom_action", custom_action)
    # NOTE: don't use a fixture for generator; instantiate it again here so it uses the mock KatSpec
    # instance.
    generator = KatGenerator()

    model.add(Mirror("m1"))

    model.analysis = custom_action(model.m1.T.ref, "lin", 0, 90, 1000)
    assert """analysis custom_action (
    &m1.T
    lin
    0
    90
    1000
)""" in generator.dump(
        model
    )

    assert """analysis custom_action (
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
