"""Kat file parser mode selection syntax tests."""

import pytest
import numpy as np
from finesse.script import KatParserError


def test_maxtem_off(parser):
    """Test HOMs when maxtem set to off."""
    model = parser.parse("maxtem off")
    assert np.all(model.homs == [[0, 0]])
    assert model.maxtem is None


def test_maxtem_zero(parser):
    """Test HOMs when maxtem set to 0."""
    model = parser.parse("maxtem 0")
    assert np.all(model.homs == [[0, 0]])
    assert model.maxtem == 0


def test_maxtem_on(parser):
    """Test HOMs when maxtem set to 2."""
    model = parser.parse("maxtem 2")
    assert np.all(model.homs == [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]])
    assert model.maxtem == 2


def test_even_modes_specify_maxtem(parser):
    """Test HOMs when modes set to even."""
    model = parser.parse("modes even 4")
    assert np.all(model.homs == [[0, 0], [0, 2], [0, 4], [2, 0], [2, 2], [4, 0]])
    assert model.maxtem == 4


def test_odd_modes_specify_maxtem(parser):
    """Test HOMs when modes set to odd."""
    model = parser.parse("modes odd 3")
    assert np.all(model.homs == [[0, 0], [0, 1], [0, 3], [1, 0], [1, 1], [3, 0]])
    assert model.maxtem == 3


def test_tangential_modes_specify_maxtem(parser):
    """Test HOMs when modes set to 5 for x-direction."""
    model = parser.parse("modes x 5")
    assert np.all(model.homs == [[0, 0], [1, 0], [2, 0], [3, 0], [4, 0], [5, 0]])
    assert model.maxtem == 5


def test_sagittal_modes_specify_maxtem(parser):
    """Test HOMs when modes set to 4 for y-direction."""
    model = parser.parse("modes y 4")
    assert np.all(model.homs == [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4]])
    assert model.maxtem == 4


def test_unique_mode_indices(parser):
    """Test HOMs when manually selected modes."""
    model = parser.parse("modes [[0, 0], [1, 1], [2, 2], [1, 1], [0, 0]]")
    assert np.all(model.homs == [[0, 0], [1, 1], [2, 2]])
    assert model.maxtem == 4


def test_single_dimension_modes_invalid(parser):
    """Test setting a single dimension mode list is invalid."""
    with pytest.raises(KatParserError):
        parser.parse("modes [3, 2]")


def test_modes_beyond_two_dimensions_are_invalid(parser):
    """Test that specifying a mode list with more than two dimensions is invalid."""
    with pytest.raises(KatParserError):
        parser.parse("modes [[[0, 1], [1, 0]], [1, 2], [3, 4], [5, 6]]")


def test_negative_maxtem_is_invalid(parser):
    """Test that maxtem cannot be negative."""
    with pytest.raises(KatParserError):
        parser.parse("maxtem -1")


def test_non_integer_maxtem_is_invalid(parser):
    """Test that maxtem cannot be floats."""
    with pytest.raises(KatParserError):
        parser.parse("maxtem 3.141")
