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
        s s0 l1.p1 m1.p1 user_gouy_x=1 user_gouy_y=1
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


def test_user_flag_is_not_set(model_without_user_gouy):
    model = model_without_user_gouy
    assert model.spaces.s0.use_user_gouy_x is False
    assert model.spaces.s0.use_user_gouy_y is False


def test_user_flag_is_set(model_with_user_gouy):
    model = model_with_user_gouy
    assert model.spaces.s0.use_user_gouy_x is True
    assert model.spaces.s0.use_user_gouy_y is True


def test_user_flag_unsets(model_with_user_gouy):
    model = model_with_user_gouy
    model.spaces.s0.gouy_x = None
    model.spaces.s0.gouy_y = None

    assert model.spaces.s0.use_user_gouy_x is False
    assert model.spaces.s0.use_user_gouy_y is False
