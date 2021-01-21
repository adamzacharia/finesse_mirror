from finesse import Model
import pytest


@pytest.fixture()
def model():
    """Fixture with module scope for quick fuzzing tests."""
    return Model()


def test_remove_mirror(model):
    model.parse("mirror m1")
    assert "m1" in model.elements
    model.remove(model.m1)
    assert "m1" not in model.elements


@pytest.mark.xfail
def test_remove_space(model):
    model.parse("mirror m1")
    model.parse("mirror m2")
    model.parse("space s1 portA=m1.p2 portB=m2.p1")
    assert "s1" in model.elements
    model.remove(model.elements["s1"])
    assert "s1" not in model.elements


def test_error_on_string(model):
    with pytest.raises(
        NotImplementedError, match=r".*Please pass the object directly.*"
    ):
        model.remove("name")
