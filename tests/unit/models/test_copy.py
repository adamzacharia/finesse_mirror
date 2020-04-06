# pylint: disable=no-member

"""Test cases for copying models."""

import copy
import pytest


# FIXME: these copy tests should use a very complicated model, ideally one with every type of
# component.


def _check_shallow_nonequivalence(mdl):
    """Checks models a and b are only shallowly non-equivalent."""
    mdl_copy = copy.copy(mdl)

    assert id(mdl) != id(mdl_copy), "Shallow copied model IDs should not match"

    # NOTE: relies on dictionaries being ordered (i.e. Python 3.7+).
    for element_a, element_b in zip(mdl.elements.values(), mdl_copy.elements.values()):
        assert id(element_a) == id(element_b), "Shallow copied element IDs should match"


def _check_deep_nonequivalence(mdl):
    """Checks models a and b are deeply non-equivalent."""
    mdl_copy = copy.copy(mdl)

    assert id(mdl) != id(mdl_copy), "Deep copied model IDs should not match"

    # NOTE: relies on dictionaries being ordered (i.e. Python 3.7+).
    for element_a, element_b in zip(mdl.elements.values(), mdl_copy.elements.values()):
        assert id(element_a) == id(
            element_b
        ), "Deep copied element IDs should not match"


def test_model_shallow_copy(simple_michelson):
    """Test that shallow copying a model results in a new model object with the same simulation \
    elements."""
    _check_shallow_nonequivalence(simple_michelson)


@pytest.mark.skip(
    "Need to implement a fixture with an analysis applied to a model - see #51"
)
def test_model_shallow_copy__post_analyses(simple_michelson__post_analysis):
    """Test that shallow copying a model having had an analysis applied to it results in a new \
    model object with the same simulation elements."""
    _check_shallow_nonequivalence(simple_michelson__post_analysis)


def test_model_deep_copy(simple_michelson):
    """Test that deep copying a model results in a new model object and new simulation elements."""
    _check_deep_nonequivalence(simple_michelson)


@pytest.mark.skip(
    "Need to implement a fixture with an analysis applied to a model - see #51"
)
def test_model_deep_copy__post_analyses(simple_michelson__post_analysis):
    """Test that deep copying a model results in a new model object and new simulation elements."""
    _check_deep_nonequivalence(simple_michelson__post_analysis)
