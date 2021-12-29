# import finesse
# finesse.init_plotting()
# import matplotlib.pyplot as plt
# import numpy as np
#
# model = finesse.Model()
# model.parse("""
# variable a -6.2831853072
#
# # A model with just a laser incident on a mirror
# l l1 P=1
# m m1 L=1 T=0
# link(l1, m1)
#
# # Make m1 a free mass
# free_mass sus m1.mech mass=1 I_yaw=1
# # Make some longitudinal to yaw coupling
# zpk Z2Y1 [] [&a, conj(&a)] gain=1
# link(sus.mech.z, Z2Y1, sus.mech.F_yaw)
#
# #zpk Z2Y2 [] [-6.2831853072] gain=-1
# #link(sus.mech.z, Z2Y2, sus.mech.F_yaw)
#
# # detect the longitudinal and yaw motion
# xd Z sus.mech.z
# xd Y sus.mech.yaw
#
# # Modulate the laser amplitude at the signal frequency
# # to generate some radiation pressure force
# fsig(1)
# sgen sig l1.amp
# """)
#
# #print(model.get_active_elec_mech_nodes())
#
# sol = model.run()
# print(sol['Z'], abs(sol['Y']))

import pytest
import finesse
from finesse.exceptions import FinesseException


@pytest.mark.parametrize("A", ("l1", "l1.p1"))
@pytest.mark.parametrize("B", ("PD", "PD.p1"))
@pytest.mark.parametrize("name", (None, "s1"))
def test_connect_optical_optical(A, B, name):
    """Each of these inputs should connect optical to optical ports by default."""
    model = finesse.Model()
    model.parse(
        """
    l l1 P=1
    readout_dc PD
    """
    )
    model.connect(A, B, name=name)
    if name is None:
        s = model.spaces.l1_p1__PD_p1
    else:
        s = model.s1

    assert s.portA == model.l1.p1
    assert s.portB == model.PD.p1


def test_connect_no_optical_port_left():
    model = finesse.Model()

    model.parse(
        """
    l l1 P=1
    readout_dc PD
    link(l1, PD)
    """
    )
    # There should be no optical ports left for link to connect here
    with pytest.raises(FinesseException):
        model.connect("l1", "PD")


@pytest.mark.parametrize("A", ("l1.amp", "l1.frq", "l1.phs"))
@pytest.mark.parametrize("B", ("PD.DC",))
@pytest.mark.parametrize("name", (None, "w1"))
def test_connect_elecrical(A, B, name):
    model = finesse.Model()
    model.parse(
        """
    l l1 P=1
    readout_dc PD
    link(l1, PD)
    """
    )
    model.connect(A, B, name=name)
    if name is None:
        _A = model.get(A)
        _B = model.get(B)
        compA = _A.component.name
        compB = _B.component.name
        w = model.get(f"wires.{compA}_{_A.name}__{compB}_{_B.name}")
    else:
        w = model.get(name)

    assert w.portA == model.get(A)
    assert w.portB == model.PD.DC


@pytest.fixture
def laser_mirror_readout_feedback():
    model = finesse.Model()
    model.parse(
        """
    l l1 P=1
    m m1
    readout_dc PD
    zpk ZPK [] []
    link(l1, m1, PD, PD.DC, ZPK, l1.amp)
    """
    )
    return model


def test_link_components(laser_mirror_readout_feedback):
    model = laser_mirror_readout_feedback
    path = model.path("l1.p1", "PD.p1")
    assert path.nodes_only == [
        model.l1.p1.o,
        model.m1.p1.i,
        model.m1.p2.o,
        model.PD.p1.i,
    ]
