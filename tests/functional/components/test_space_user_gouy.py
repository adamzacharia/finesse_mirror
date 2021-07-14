import pytest
import finesse


@pytest.fixture
def model_without_user_gouy():
    base = finesse.Model()
    base.parse(
        """
        l l1
        s s0 l1.p1 m1.p1
        m m1
        """
    )

    base.run()

    return base


@pytest.fixture
def model_with_user_gouy():
    base = finesse.Model()
    base.parse(
        """
        l l1
        s s0 l1.p1 m1.p1 user_gouy_x=1 user_gouy_y=2
        m m1
        """
    )

    base.run()

    return base


@pytest.fixture
def model_with_stable_cavity():
    base = finesse.Model()
    base.parse(
        """
        l l1
        s s0 l1.p1 m1.p1
        m m1
        s cav m1.p1 m2.p2
        m m2
        cav cavity m1.p2.o
        """
    )

    base.run()

    return base


def test_getter_returns_calculated_gouy_without_user(model_without_user_gouy):
    model = model_without_user_gouy
    assert model.spaces.s0.gouy_x is model.spaces.s0._gouy_x
    assert model.spaces.s0.gouy_y is model.spaces.s0._gouy_y


def test_getter_returns_user_gouy_with_user(model_with_user_gouy):
    model = model_with_user_gouy
    assert model.spaces.s0.gouy_x is model.spaces.s0.user_gouy_x
    assert model.spaces.s0.gouy_y is model.spaces.s0.user_gouy_y


def test_user_gouy_is_none_without_user(model_without_user_gouy):
    model = model_without_user_gouy
    assert model.spaces.s0.user_gouy_x.value is None
    assert model.spaces.s0.user_gouy_y.value is None


def test_user_gouy_is_none_with_user(model_with_user_gouy):
    model = model_with_user_gouy
    assert model.spaces.s0.user_gouy_x.value == 1.0
    assert model.spaces.s0.user_gouy_y.value == 2.0
