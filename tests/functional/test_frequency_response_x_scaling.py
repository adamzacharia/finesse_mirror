"""This test ensures the output of `run_fsig_sweep` performed by the `FrequencyResponse`
action is independent of `x_scale`."""
from finesse import Model
from finesse.analysis.actions import FrequencyResponse

import numpy as np

import pytest


@pytest.fixture()
def swinging_mirror_no_filter():
    model = Model()
    model.parse(
        """
        l L0 P=0
        m m1 R=1 T=0

        pendulum m1_sus m1.mech mass=1

        fsig(1)
        """
    )
    return model


@pytest.fixture()
def swinging_mirror_with_e_filter():
    model = Model()
    model.parse(
        """
        l L0 P=0
        m m1 R=1 T=0

        zpk ctrl [] [] 1 gain=1

        pendulum m1_sus m1.mech mass=1

        link(ctrl, m1.mech.F_z)

        fsig(1)
        """
    )
    return model


@pytest.fixture()
def swinging_mirror_with_m_filter():
    model = Model()
    model.parse(
        """
        l L0 P=0
        m m1 R=1 T=0

        pendulum m1_sus m1.mech mass=1

        zpk filter [] [] 1 gain=1

        link(m1.mech.z, filter)

        fsig(1)
        """
    )
    return model


@pytest.fixture()
def swinging_mirror_with_both_filters():
    model = Model()
    model.parse(
        """
        l L0 P=0
        m m1 R=1 T=0

        zpk ctrl [] [] 1 gain=1
        pendulum m1_sus m1.mech mass=1
        link(ctrl, m1.mech.F_z)

        zpk filter [] [] 1 gain=1
        link(m1.mech.z, filter)

        fsig(1)
        """
    )
    return model


def get_outs(model, inject_into, read_out_of):
    f = np.logspace(-1, 6, 1001)

    model1 = model.deepcopy()
    model1._settings.x_scale = 1e-9
    out1 = model.run(FrequencyResponse(f, inject_into, read_out_of))

    model2 = model.deepcopy()
    model2._settings.x_scale = 1
    out2 = model.run(FrequencyResponse(f, inject_into, read_out_of))

    return out1[0], out2[0]


def test_frequency_response_x_scale_m_to_m(swinging_mirror_no_filter):
    """Test effect of changing x_scale on mech to mech frequency response."""

    out1, out2 = get_outs(swinging_mirror_no_filter, "m1.mech.F_z", "m1.mech.z")
    assert abs(out1 - out2).all() <= 1e-15


def test_frequency_response_x_scale_e_to_m(swinging_mirror_with_e_filter):
    """Test effect of changing x_scale on elec to mech frequency response."""

    out1, out2 = get_outs(swinging_mirror_with_e_filter, "ctrl.p1", "m1.mech.z")
    assert abs(out1 - out2).all() <= 1e-15


def test_frequency_response_x_scale_e_to_e(swinging_mirror_with_both_filters):
    """Test effect of changing x_scale on elec to mech frequency response."""

    out1, out2 = get_outs(swinging_mirror_with_both_filters, "ctrl.p1", "filter.p2")
    assert abs(out1 - out2).all() <= 1e-15


def test_frequency_response_x_scale_m_to_e(swinging_mirror_with_m_filter):
    """Test effect of changing x_scale on mech to mech frequency response."""

    out1, out2 = get_outs(swinging_mirror_with_m_filter, "m1.mech.F_z", "filter.p2")
    assert abs(out1 - out2).all() <= 1e-15
