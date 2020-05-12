"""Test modes command parsing."""

import numpy as np


def test_modes(parser):
    """Test that the modes command parses correctly."""
    model = parser.parse("model modes [[0, 1], [1, 0]]")
    assert np.all(model.homs == [[0, 1], [1, 0]])


def test_modes_implied_namespace(parser):
    """Test that the modes command without "model" parses correctly."""
    model_with = parser.parse("model modes [[0, 1], [1, 0]]")
    model_without = parser.parse("modes [[0, 1], [1, 0]]")

    assert np.all(model_with.homs == model_without.homs)
