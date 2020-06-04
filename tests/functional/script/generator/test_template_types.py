"""Kat script beamsplitter component generator unit tests."""

import numpy as np
from finesse.components import Beamsplitter
from finesse.script.spec import TemplateSpec


def test_default_params__positional_arg_mode(generator):
    """Test dumped kat script for a component with default parameters, in positional argument \
    mode."""
    assert (
        generator.element_script(
            Beamsplitter("bs1"), template_flags=TemplateSpec.STANDARD
        )
        == "bs bs1 0.5 0.5 0.0"
    )


def test_default_params__keyword_arg_mode(generator):
    """Test dumped kat script for a component with default parameters, in keyword argument mode."""
    assert (
        generator.element_script(
            Beamsplitter("bs1"), template_flags=TemplateSpec.KWARGS
        )
        == "bs bs1 R=0.5 T=0.5 L=0.0"
    )


def test_custom_params__positional_arg_mode(generator):
    """Test dumped kat script for a component with custom parameters, in positional argument \
    mode."""
    assert (
        generator.element_script(
            Beamsplitter(
                "bs1",
                R=0.95,
                T=0.04,
                L=0.01,
                phi=0,  # This is the default value.
                alpha=45,
                Rc=(10, 11),
                xbeta=0.1,
                ybeta=0.2,
                mass=np.inf,  # This is the default value.
            ),
            template_flags=TemplateSpec.STANDARD,
        )
        # Phi still gets dumped because it's followed by non-default values, but mass and
        # signal_gain do not because they are defaults and not followed by a non-default value.
        == "bs bs1 0.95 0.04 0.01 0 45 [10, 11] 0.1 0.2"
    )


def test_custom_params__keyword_arg_mode(generator):
    """Test dumped kat script for a component with custom parameters, in keyword argument mode."""
    assert (
        generator.element_script(
            Beamsplitter(
                "bs1",
                R=0.95,
                T=0.04,
                L=0.01,
                phi=0,  # This is the default value.
                alpha=45,
                Rc=(10, 11),
                xbeta=0.1,
                ybeta=0.2,
                mass=np.inf,  # This is the default value.
            ),
            template_flags=TemplateSpec.KWARGS,
        )
        # No phi, mass nor signal_gain gets dumped.
        == "bs bs1 R=0.95 T=0.04 L=0.01 alpha=45 Rc=[10, 11] xbeta=0.1 ybeta=0.2"
    )
