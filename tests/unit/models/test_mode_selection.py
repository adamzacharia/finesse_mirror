# pylint: disable=no-member

"""Test cases for selecting modes to include in a model."""

import pytest
from ..fixtures import model


def test_maxtem_off(model):
    model.maxtem = "off"
    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_maxtem_zero(model):
    model.maxtem = 0
    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem == 0


def test_maxtem_on(model):
    model.maxtem = 2
    homs = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 2


def test_maxtem_on_increased(model):
    model.maxtem = 1
    homs = [[0, 0], [0, 1], [1, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 1

    model.maxtem = 2
    homs = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 2


def test_maxtem_on_decreased(model):
    model.maxtem = 2
    homs = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 2

    model.maxtem = 1
    homs = [[0, 0], [0, 1], [1, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 1


def test_maxtem_on_to_off(model):
    model.maxtem = 1
    homs = [[0, 0], [0, 1], [1, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 1

    model.maxtem = "off"
    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_even_modes_specify_maxtem(model):
    model.select_modes("even", 4)

    homs = [[0, 0], [0, 2], [0, 4], [2, 0], [2, 2], [4, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 4


def test_even_modes_model_maxtem(model):
    model.maxtem = 2
    model.homs = "even"

    homs = [[0, 0], [0, 2], [2, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 2


def test_odd_modes_specify_maxtem(model):
    model.select_modes("odd", 3)

    homs = [[0, 0], [0, 1], [0, 3], [1, 0], [1, 1], [3, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 3


def test_odd_modes_model_maxtem(model):
    model.maxtem = 2
    model.homs = "odd"

    homs = [[0, 0], [0, 1], [1, 0], [1, 1]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 2


def test_tangential_modes_specify_maxtem(model):
    model.select_modes("x", 5)

    homs = [[0, 0], [1, 0], [2, 0], [3, 0], [4, 0], [5, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 5


def test_tangential_modes_model_maxtem(model):
    model.maxtem = 3
    model.select_modes("x")

    homs = [[0, 0], [1, 0], [2, 0], [3, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 3


def test_sagittal_modes_specify_maxtem(model):
    model.select_modes("y", 4)

    homs = [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 4


def test_sagittal_modes_model_maxtem(model):
    model.maxtem = 3
    model.select_modes("y")

    homs = [[0, 0], [0, 1], [0, 2], [0, 3]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 3


def test_insert_single_mode(model):
    model.maxtem = 3
    model.select_modes("x")
    model.include_modes("11")

    homs = [[0, 0], [1, 0], [1, 1], [2, 0], [3, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 3


def test_insert_multiple_modes(model):
    model.select_modes("even", 4)
    model.include_modes(["11", "32", "50"])

    homs = [[0, 0], [0, 2], [0, 4], [1, 1], [2, 0], [2, 2], [3, 2], [4, 0], [5, 0]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 5


def test_negative_maxtem(model):
    with pytest.raises(ValueError):
        model.maxtem = -1

    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_non_integer_maxtem(model):
    with pytest.raises(ValueError):
        model.maxtem = 3.4

    assert model.homs.tolist() == [[0, 0]]
    assert model.maxtem is None


def test_unique_mode_indices(model):
    model.select_modes(["00", "11", "22", "11", "00"])

    homs = [[0, 0], [1, 1], [2, 2]]
    assert model.homs.tolist() == homs
    assert model.maxtem == 4
