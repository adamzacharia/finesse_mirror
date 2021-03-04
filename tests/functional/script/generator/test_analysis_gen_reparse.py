"""Test that generated kat script for models with various analyses parses back into equivalent
models."""

import pytest
from finesse import Model
from finesse.components import Mirror
from finesse.analysis.actions import BeamTrace, Xaxis, PrintModel, Plot, Parallel
from ....util import assert_generate_reparse_equivalent


@pytest.fixture
def analysis_model():
    """Model to use for analysis tests."""
    model = Model()
    model.add(Mirror("m1", T=1000e-6, L=0))
    model.add(Mirror("m2", T=500e-6, L=0))
    model.add(Mirror("m3", T=100e-6, L=0))
    return model


def test_xaxis(analysis_model, parser, generator):
    """Test that kat script generated for a model with xaxis parses into the same model."""
    analysis_model.analysis = Xaxis(
        "m1.phi",
        "lin",
        0,
        90,
        1000,
        relative=True,
        pre_step=Xaxis("m2.phi", "lin", 45, -45, 2000, relative=False,),
        post_step=PrintModel(),
        on_complete=Plot(),
    )
    assert_generate_reparse_equivalent(parser, generator, analysis_model)


def test_action_with_var_args(analysis_model, parser, generator):
    """Test that kat script generated for a model with an action with variable arguments parses \
    into the same model."""
    analysis_model.analysis = Parallel(
        Xaxis("m1.phi", "lin", -45, 45, 100), Xaxis("m2.phi", "lin", 90, 0, 200)
    )
    assert_generate_reparse_equivalent(parser, generator, analysis_model)


def test_action_with_var_kwargs(analysis_model, parser, generator):
    """Test that kat script generated for a model with an action with variable keyword arguments \
    parses into the same model."""
    analysis_model.analysis = BeamTrace(
        "my_beam_trace", set_symmetric=True, store=True, solution_name="test"
    )
    assert_generate_reparse_equivalent(parser, generator, analysis_model)
