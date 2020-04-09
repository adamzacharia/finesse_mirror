"""Test cases for copying models."""

import copy
import pytest
from ....util import cavities_equal


@pytest.fixture(scope="module")
def deep_copied_model(complicated_ifo_for_copying):
    """Deep copied complicated model.

    Tests that use this fixture rely on all of the checked parameters NOT BEING EMPTY. That means
    the model here should have components, cavities and detectors.
    """
    if (
        not complicated_ifo_for_copying.components
        or not complicated_ifo_for_copying.cavities
        or not complicated_ifo_for_copying.detectors
    ):
        raise ValueError(
            "deep_copied_model requires a model with components, cavities and detectors"
        )

    return complicated_ifo_for_copying, copy.deepcopy(complicated_ifo_for_copying)


def test_deep_copy_ids_dont_match(deep_copied_model):
    """Check that deep copied model IDs are different."""
    original, copied = deep_copied_model
    assert id(original) != id(copied)


def test_deep_copy_networks_dont_match(deep_copied_model):
    """Check that deep copied model networks are the same."""
    original, copied = deep_copied_model
    assert original.network != copied.network


def test_deep_copy_optical_networks_match(deep_copied_model):
    """Check that deep copied model optical networks are the same."""
    original, copied = deep_copied_model
    assert original.optical_network != copied.optical_network


@pytest.mark.xfail(message="Division by zero")
def test_deep_copy_cavities_match(deep_copied_model):
    """Check that deep copied model cavities are the same."""
    original, copied = deep_copied_model
    assert original.cavities != copied.cavities

    for original_cavity, copied_cavity in zip(original.cavities, copied.cavities):
        assert cavities_equal(original_cavity, copied_cavity)


def test_deep_copy_components_match(deep_copied_model):
    """Check that deep copied model components are the same."""
    original, copied = deep_copied_model
    assert original.components != copied.components


def test_deep_copy_detectors_match(deep_copied_model):
    """Check that deep copied model detectors are the same."""
    original, copied = deep_copied_model
    assert original.detectors != copied.detectors


def test_deep_copy_elements_match(deep_copied_model):
    """Check that deep copied model elements are the same."""
    original, copied = deep_copied_model
    assert original.elements != copied.elements
