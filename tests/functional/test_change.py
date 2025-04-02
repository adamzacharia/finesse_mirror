import pytest

from finesse.analysis.actions import Change


def test_change(model):
    model.parse("l l1")
    with pytest.raises(ValueError):
        model.run(Change({model.l1.name: "new_laser_name"}))
    with pytest.raises(TypeError):
        model.run(Change({model.l1.dofs: 5}))
    with pytest.raises(TypeError):
        model.run(Change({model.l1: 5}))
    with pytest.raises(ValueError):
        model.run(Change({"l1": 5}))
    with pytest.raises(ValueError):
        model.run(Change({"l1.dofs": 5}))
