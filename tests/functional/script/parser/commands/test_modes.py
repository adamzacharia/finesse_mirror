"""Test modes command parsing."""

import numpy as np


def test_modes(parser):
    """Test that the modes command parses correctly."""
    model = parser.parse("modes [[0, 1], [1, 0]]")
    assert np.all(model.homs == [[0, 1], [1, 0]])
