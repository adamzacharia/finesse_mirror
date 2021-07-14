import pytest
import finesse
import numpy as np


@pytest.fixture
def simple_cavity_model():
    def getmodel(user_gouy=""):
        model = finesse.Model()
        model.parse(
            f"""
            l l1
            s s0 l1.p1 m1.p1
            m m1 Rc=-0.5
            s cav m1.p2 m2.p1 L=0.25 {user_gouy}
            m m2 Rc=0.5
            cav cavity m1.p2.o
            """
        )

        return model

    return getmodel


def test_getter_returns_calculated_gouy_without_user(simple_cavity_model):
    model = simple_cavity_model()

    assert model.spaces.s0.gouy_x is model.spaces.s0._gouy_x
    assert model.spaces.s0.gouy_y is model.spaces.s0._gouy_y
    assert model.spaces.cav.gouy_x is model.spaces.cav._gouy_x
    assert model.spaces.cav.gouy_y is model.spaces.cav._gouy_y


def test_getter_returns_user_gouy_with_user(simple_cavity_model):
    model = simple_cavity_model("user_gouy_x=1 user_gouy_y=2")

    assert model.spaces.s0.gouy_x is model.spaces.s0._gouy_x
    assert model.spaces.s0.gouy_y is model.spaces.s0._gouy_y
    assert model.spaces.cav.gouy_x is model.spaces.cav.user_gouy_x
    assert model.spaces.cav.gouy_y is model.spaces.cav.user_gouy_y


def test_user_gouy_is_none_without_user(simple_cavity_model):
    model = simple_cavity_model()

    assert model.spaces.s0.user_gouy_x.value is None
    assert model.spaces.s0.user_gouy_y.value is None
    assert model.spaces.cav.user_gouy_x.value is None
    assert model.spaces.cav.user_gouy_y.value is None


def test_user_gouy_is_none_with_user(simple_cavity_model):
    model = simple_cavity_model("user_gouy_x=1 user_gouy_y=2")

    assert model.spaces.s0.user_gouy_x.value is None
    assert model.spaces.s0.user_gouy_y.value is None
    assert model.spaces.cav.user_gouy_x.value == 1.0
    assert model.spaces.cav.user_gouy_y.value == 2.0


def test_gouy_is_being_set_during_run(simple_cavity_model):
    model = simple_cavity_model()
    model.run()

    assert np.isclose(model.spaces.cav.gouy_x.value, 60.0)
    assert np.isclose(model.spaces.cav.gouy_y.value, 60.0)


# def test_user_flag_not_set(simple_cavity_model):
#     # the user gouy flag should not be set by default
#     model = simple_cavity_model()

#     # assert the flag is not set
#     assert model.spaces.cav.use_user_gouy_x is False
#     assert model.spaces.cav.use_user_gouy_y is False


# def test_gouy_defaults_to_zero(simple_cavity_model):
#     # the default gouy values should be zero
#     model = simple_cavity_model()

#     # assert the values are zero
#     assert model.spaces.cav.gouy_x.value == 0.0
#     assert model.spaces.cav.gouy_y.value == 0.0


# def test_gouy_default_behavior(simple_cavity_model):
#     # default behavior should provide calculated gouy values after a run
#     model = simple_cavity_model()

#     # run the model
#     model.run()

#     # assert the expected values
#     assert np.isclose(model.spaces.cav.gouy_x.value, 60.0)
#     assert np.isclose(model.spaces.cav.gouy_y.value, 60.0)


# def test_user_flag_is_set(simple_cavity_model):
#     # user gouy flag should be set if user provides values
#     model = simple_cavity_model("gouy_x=10 gouy_y=10")

#     # assert the flag is set
#     assert model.spaces.cav.use_user_gouy_x is True
#     assert model.spaces.cav.use_user_gouy_y is True


# def test_user_gouy_value_sets(simple_cavity_model):
#     # the user should be able to manually set the gouy value
#     model = simple_cavity_model("gouy_x=10 gouy_y=10")

#     # set the gouy phases
#     model.spaces.cav.set_gouy_x(1)
#     model.spaces.cav.set_gouy_y(2)

#     # assert they are set
#     assert model.spaces.cav.gouy_x == 1.0
#     assert model.spaces.cav.gouy_y == 2.0


# def test_user_flag_unsets(simple_cavity_model):
#     # if the user sets the gouy to none the flag should be unset
#     model = simple_cavity_model("gouy_x=10 gouy_y=10")

#     # unset the gouy phases
#     model.spaces.cav.set_gouy_x(None)
#     model.spaces.cav.set_gouy_y(None)

#     # assert the flag is unset
#     assert model.spaces.cav.use_user_gouy_x is False
#     assert model.spaces.cav.use_user_gouy_y is False


# def test_user_gouy_are_not_overwritten(simple_cavity_model):
#     # if the user sets a gouy phase the value should remain after a run
#     model = simple_cavity_model("gouy_x=1 gouy_y=2")

#     # run the model
#     model.run()

#     # values should be the same
#     assert model.spaces.cav.gouy_x == 1.0
#     assert model.spaces.cav.gouy_y == 2.0


# def test_gouy_value_reverts_to_computed_after_unset(simple_cavity_model):
#     # if the user sets the gouy to none after a run
#     # then the value should revert to the computed value
#     model = simple_cavity_model("gouy_x=10 gouy_y=10")

#     # run the model
#     model.run()

#     # unset the user gouy
#     model.spaces.cav.set_gouy_x(None)
#     model.spaces.cav.set_gouy_y(None)

#     # assert the correct values
#     assert np.isclose(model.spaces.cav.gouy_x.value, 60.0)
#     assert np.isclose(model.spaces.cav.gouy_y.value, 60.0)
