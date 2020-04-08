# pylint: disable=no-member

"""Test cases for copying models."""

import copy
import pytest
import numpy as np


# FIXME: these copy tests should use a very complicated model, ideally one with every type of
# component.


def _check_shallow_nonequivalence(mdl):
    """Checks models a and b are only shallowly non-equivalent."""
    mdl_copy = copy.copy(mdl)

    assert id(mdl) != id(mdl_copy), "Shallow copied model IDs should not match"

    assert mdl.network == mdl_copy.network, "Shallow copied model networks should match"
    assert (
        mdl.optical_network == mdl_copy.optical_network
    ), "Shallow copied model optical networks should match"
    assert (
        mdl.cavities == mdl_copy.cavities
    ), "Shallow copied model cavities should match"
    assert (
        mdl.components == mdl_copy.components
    ), "Shallow copied model components should match"
    assert (
        mdl.detectors == mdl_copy.detectors
    ), "Shallow copied model detectors should match"
    assert (
        mdl.elements == mdl_copy.elements
    ), "Shallow copied model elements should match"


def _check_deep_nonequivalence(mdl):
    """Checks models a and b are deeply non-equivalent.

    This test relies on all of the checked parameters NOT BEING EMPTY. That means the checked model
    should have components, cavities and detectors.
    """
    mdl_copy = copy.deepcopy(mdl)

    if not mdl.components or not mdl.cavities or not mdl.detectors:
        raise ValueError(
            "_check_deep_equivalence requires a model with components, cavities and detectors"
        )

    assert id(mdl) != id(mdl_copy), "Deep copied model IDs should not match"

    assert (
        mdl.network != mdl_copy.network
    ), "Deep copied model networks should not match"
    assert (
        mdl.optical_network != mdl_copy.optical_network
    ), "Deep copied model optical networks should not match"
    assert (
        mdl.cavities != mdl_copy.cavities
    ), "Deep copied model cavities should not match"
    assert (
        mdl.components != mdl_copy.components
    ), "Deep copied model components should not match"
    assert (
        mdl.detectors != mdl_copy.detectors
    ), "Deep copied model detectors should not match"
    assert (
        mdl.elements != mdl_copy.elements
    ), "Deep copied model elements should not match"


def test_model_shallow_copy(fabry_perot_michelson):
    """Test that shallow copying a model results in a new model object with the same simulation \
    elements."""
    _check_shallow_nonequivalence(fabry_perot_michelson)


@pytest.mark.skip(
    "Need to implement a fixture with an analysis applied to a model - see #51"
)
def test_model_shallow_copy__post_analyses(fabry_perot_michelson__post_analysis):
    """Test that shallow copying a model having had an analysis applied to it results in a new \
    model object with the same simulation elements."""
    _check_shallow_nonequivalence(fabry_perot_michelson__post_analysis)


def test_model_deep_copy(fabry_perot_michelson):
    """Test that deep copying a model results in a new model object and new simulation elements."""
    _check_deep_nonequivalence(fabry_perot_michelson)


@pytest.mark.skip(
    "Need to implement a fixture with an analysis applied to a model - see #51"
)
def test_model_deep_copy__post_analyses(fabry_perot_michelson__post_analysis):
    """Test that deep copying a model results in a new model object and new simulation elements."""
    _check_deep_nonequivalence(fabry_perot_michelson__post_analysis)
