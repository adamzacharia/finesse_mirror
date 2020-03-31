"""Model element unit tests."""

import pytest
from finesse.components.general import ModelElement
from .fixtures.model_element_names import non_ascii_names


class MockModelElement(ModelElement):
    """Mock component that supports the `name` constructor parameter."""

    pass


def test_name__empty_invalid():
    """Test that empty strings as names are invalid."""
    with pytest.raises(ValueError):
        MockModelElement(name="")


def test_name__non_ascii_invalid(non_ascii_names):
    """Test that non-ASCII characters are invalid."""
    with pytest.raises(ValueError):
        MockModelElement(name=non_ascii_names)
