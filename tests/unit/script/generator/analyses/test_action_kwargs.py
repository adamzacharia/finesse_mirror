"""Kat script action with kwargs generator unit tests."""

from finesse.analysis.actions import BeamTrace


def test_action_with_kwargs(generator, analysis_model):
    """Test dumped kat script for an action with keyword arguments."""
    analysis_model.analysis = BeamTrace(
        "my_beam_trace", set_symmetric=True, store=True, solution_name="test"
    )
    assert (
        generator.analysis_script(analysis_model.analysis)
        == """analysis beam_trace (
    "my_beam_trace"
    set_symmetric=true
    store=true
    solution_name="test"
)"""
    )
