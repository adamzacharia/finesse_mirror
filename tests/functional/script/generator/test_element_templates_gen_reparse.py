"""Test that generated kat script for models with various elements parses back into equivalent
models for various template types."""

import numpy as np
from finesse import Model
from finesse.components import Beamsplitter
from finesse.analysis.actions import Noxaxis
from finesse.script.spec import TemplateSpec
from ....util import assert_generate_reparse_equivalent


def test_beamsplitter_gen_parse__positional_args(parser, generator):
    """Test that kat script generated from beam splitter parses into the same component, in \
    positional argument dump mode."""
    model = Model()
    beamsplitter = Beamsplitter(
        "bs1",
        R=0.5,
        T=0.49,
        L=0.01,
        phi=0,  # This is the default value.
        alpha=45,
        Rc=1e3,
        xbeta=0.1,
        ybeta=0.2,
        mass=np.inf,  # This is the default value.
    )
    model.add(beamsplitter)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(
        parser, generator, model, template_flags=~TemplateSpec.KWARGS
    )


def test_beamsplitter_gen_parse__keyword_args(parser, generator):
    """Test that kat script generated from beam splitter parses into the same component, in \
    keyword argument dump mode."""
    model = Model()
    beamsplitter = Beamsplitter(
        "bs1",
        R=0.5,
        T=0.49,
        L=0.01,
        phi=0,  # This is the default value.
        alpha=45,
        Rc=1e3,
        xbeta=0.1,
        ybeta=0.2,
        mass=np.inf,  # This is the default value.
    )
    model.add(beamsplitter)
    model.analysis = Noxaxis()
    assert_generate_reparse_equivalent(
        parser, generator, model, template_flags=TemplateSpec.KWARGS
    )
