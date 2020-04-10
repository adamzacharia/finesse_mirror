# pylint: disable=no-member

"""Test cases for selecting modes to include in a model."""

import pytest


def test_maxtem_off(model):
    """Test HOMs when maxtem set to off."""
    model.maxtem = "off"
    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_maxtem_zero(model):
    """Test HOMs when maxtem set to 0."""
    model.maxtem = 0
    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem == 0


def test_maxtem_on(model):
    """Test HOMs when maxtem set to 2."""
    model.maxtem = 2
    assert model.homs.tolist() == [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
    assert model.maxtem == 2


def test_maxtem_on_increased(model):
    """Test HOMs when maxtem set higher."""
    model.maxtem = 1
    assert model.homs.tolist() == [[0, 0], [0, 1], [1, 0]]
    assert model.maxtem == 1

    model.maxtem = 2
    assert model.homs.tolist() == [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
    assert model.maxtem == 2


def test_maxtem_on_decreased(model):
    """Test HOMs when maxtem set lower."""
    model.maxtem = 2
    assert model.homs.tolist() == [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
    assert model.maxtem == 2

    model.maxtem = 1
    assert model.homs.tolist() == [[0, 0], [0, 1], [1, 0]]
    assert model.maxtem == 1


def test_maxtem_on_to_off(model):
    """Test HOMs when maxtem set to 1 then off."""
    model.maxtem = 1
    assert model.homs.tolist() == [[0, 0], [0, 1], [1, 0]]
    assert model.maxtem == 1

    model.maxtem = "off"
    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_even_modes_specify_maxtem(model):
    """Test HOMs when modes set to even."""
    model.select_modes("even", 4)

    assert model.homs.tolist() == [[0, 0], [0, 2], [0, 4], [2, 0], [2, 2], [4, 0]]
    assert model.maxtem == 4


def test_even_modes_model_maxtem(model):
    """Test HOMs when maxtem set to 2 and modes set to even."""
    model.maxtem = 2
    model.homs = "even"

    assert model.homs.tolist() == [[0, 0], [0, 2], [2, 0]]
    assert model.maxtem == 2


def test_odd_modes_specify_maxtem(model):
    """Test HOMs when modes set to odd."""
    model.select_modes("odd", 3)

    assert model.homs.tolist() == [[0, 0], [0, 1], [0, 3], [1, 0], [1, 1], [3, 0]]
    assert model.maxtem == 3


def test_odd_modes_model_maxtem(model):
    """Test HOMs when maxtem set to 2 and modes set to odd."""
    model.maxtem = 2
    model.homs = "odd"

    assert model.homs.tolist() == [[0, 0], [0, 1], [1, 0], [1, 1]]
    assert model.maxtem == 2


def test_tangential_modes_specify_maxtem(model):
    """Test HOMs when modes set to 5 for x-direction."""
    model.select_modes("x", 5)

    assert model.homs.tolist() == [[0, 0], [1, 0], [2, 0], [3, 0], [4, 0], [5, 0]]
    assert model.maxtem == 5


def test_tangential_modes_model_maxtem(model):
    """Test HOMs when maxtem set to 3 and modes set to x-direction."""
    model.maxtem = 3
    model.select_modes("x")

    assert model.homs.tolist() == [[0, 0], [1, 0], [2, 0], [3, 0]]
    assert model.maxtem == 3


def test_sagittal_modes_specify_maxtem(model):
    """Test HOMs when modes set to 4 for y-direction."""
    model.select_modes("y", 4)

    assert model.homs.tolist() == [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4]]
    assert model.maxtem == 4


def test_sagittal_modes_model_maxtem(model):
    """Test HOMs when maxtem set to 3 and modes set to y-direction."""
    model.maxtem = 3
    model.select_modes("y")

    assert model.homs.tolist() == [[0, 0], [0, 1], [0, 2], [0, 3]]
    assert model.maxtem == 3


def test_insert_single_mode(model):
    """Test HOMs when maxtem set to 3 and modes set to x-direction, with extra mode included."""
    model.maxtem = 3
    model.select_modes("x")
    model.include_modes("11")

    assert model.homs.tolist() == [[0, 0], [1, 0], [1, 1], [2, 0], [3, 0]]
    assert model.maxtem == 3


def test_insert_multiple_modes(model):
    """Test HOMs when maxtem set to even 4 modes, with extra mode included."""
    model.select_modes("even", 4)
    model.include_modes(["11", "32", "50"])

    assert model.homs.tolist() == [
        [0, 0],
        [0, 2],
        [0, 4],
        [1, 1],
        [2, 0],
        [2, 2],
        [3, 2],
        [4, 0],
        [5, 0],
    ]
    assert model.maxtem == 5


def test_negative_maxtem(model):
    """Test that maxtem cannot be negative."""
    with pytest.raises(ValueError):
        model.maxtem = -1
    with pytest.raises(ValueError):
        model.maxtem = -314

    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_non_integer_maxtem(model):
    """Test that maxtem cannot be floats."""
    with pytest.raises(ValueError):
        model.maxtem = 3.4
    with pytest.raises(ValueError):
        model.maxtem = -3.4

    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_unique_mode_indices(model):
    """Test HOMs when manually selected modes."""
    model.select_modes(["00", "11", "22", "11", "00"])

    assert model.homs.tolist() == [[0, 0], [1, 1], [2, 2]]
    assert model.maxtem == 4
