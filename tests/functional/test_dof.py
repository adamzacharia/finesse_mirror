import finesse

import finesse.components as fc
import finesse.analysis.actions as fa
import finesse.detectors as fd

from finesse.analysis.actions import FrequencyResponse, For
from finesse.components import LocalDegreeOfFreedom, DegreeOfFreedom

import numpy as np
import pytest


def test_symbolic_dof_power():
    model = finesse.script.parse(
        """
    var Y 1
    l l1
    readout_dc PD
    link(l1, PD)
    dof INT l1.dofs.pwr Y
    fsig(1)
    """
    )

    values = [1, 2, 3, 4, 5]
    out = model.run(
        For(
            model.Y,
            values,
            FrequencyResponse([1], [model.INT.AC.i], [model.PD.DC.o]),
        )
    )

    result = [complex(sol.out.squeeze()) for sol in out.children]
    assert np.allclose(values, result)


def test_ldof_network_edges():
    model = finesse.script.parse(
        """
    var Y 1
    l l1
    readout_dc PD
    link(l1, PD)
    dof INT l1.dofs.amp Y
    fsig(1)
    """
    )
    DOF = model.INT
    AC_IN = model.l1.dofs.amp.AC_IN.full_name
    AC_OUT = model.l1.dofs.amp.AC_OUT.full_name

    assert (AC_OUT, DOF.AC.o.full_name) in model.network.out_edges(AC_OUT)
    assert (DOF.AC.i.full_name, AC_IN) in model.network.in_edges(AC_IN)


@pytest.mark.parametrize("IN", [None, "l1.amp.i"])
@pytest.mark.parametrize("OUT", ["l1.amp.i", None])
def test_custom_local_dof(IN, OUT):
    model = finesse.script.parse(
        """
    l l1
    readout_dc PD
    link(l1, PD)
    fsig(1)
    """
    )
    l1 = model.l1
    ldof = LocalDegreeOfFreedom(
        "ldof",
        l1.P,
        None if IN is None else model.get(IN),
        None,
        None if OUT is None else model.get(OUT),
    )

    DOF = model.add(DegreeOfFreedom("DOF", ldof, 1))

    if IN is not None:
        AC_IN = ldof.AC_IN.full_name
        assert (DOF.AC.i.full_name, AC_IN) in model.network.in_edges(AC_IN)
        sol = model.run(
            FrequencyResponse([1], IN, [DOF.AC.i]),
        )
        assert np.all(sol.out == 0)

    if OUT is not None:
        AC_OUT = ldof.AC_OUT.full_name
        assert (AC_OUT, DOF.AC.o.full_name) in model.network.out_edges(AC_OUT)
        sol = model.run(
            FrequencyResponse([1], OUT, [OUT, DOF.AC.o]),
        )
        assert np.all(sol.out == 1)


def test_external_set():
    model = finesse.script.parse(
        """
        var Y 1
        l l1
        readout_dc PD
        link(l1, PD)
        dof INT l1.dofs.amp Y
        fsig(1)
        """
    )

    assert model.l1.P == 1 + model.Y.ref * model.INT.DC.ref


def test_external_set_error():
    from finesse.exceptions import ExternallyControlledException

    model = finesse.script.parse(
        """
        var Y 1
        l l1
        readout_dc PD
        link(l1, PD)
        dof INT l1.dofs.pwr Y
        fsig(1)
        """
    )
    with pytest.raises(ExternallyControlledException):
        model.run("xaxis(l1.P, lin, 0, 1, 1)")


def test_dof_direct_vs_indirect_DC_change():
    # See issue https://gitlab.com/ifosim/finesse/finesse3/-/issues/691
    model = finesse.Model()
    model.add(fc.Mirror("m1", Rc=0.55))
    model.add(fc.Mirror("m2", Rc=0.55))
    model.connect(model.m1.p1, model.m2.p1, 1)
    model.add(fc.Cavity("cav1", model.m2.p1.o))
    model.add(fc.Laser("l1"))
    model.connect(model.l1.p1, model.m1.p2)
    model.add(fc.DegreeOfFreedom("dof_yaw", model.m2.dofs.yaw, +1))
    model.add(fd.AmplitudeDetector("ad_00", model.m2.p1.o, f=0, n=0, m=0))
    model.add(fd.AmplitudeDetector("ad_10", model.m2.p1.o, f=0, n=1, m=0))
    model.modes(maxtem=1)

    actions = fa.Series(fa.Noxaxis(), fa.DCFields())
    delta = 1e-4  # make large enough that allclose easily sees a difference

    with model.temporary_parameters():
        model.m2.xbeta = delta
        A = model.run(actions)

    with model.temporary_parameters():
        model.dof_yaw.DC = delta
        B = model.run(actions)

    # check that all fields everywhere are the same
    assert np.allclose(*[A["dcfields"].fields, B["dcfields"].fields])
    # Check that detectors are indeed updated correctly
    assert np.allclose(*[A["noxaxis"]["ad_10"], B["noxaxis"]["ad_10"]])
    assert np.allclose(*[A["noxaxis"]["ad_00"], B["noxaxis"]["ad_00"]])


def test_dof_direct_vs_indirect_AC_drive():
    # See issue https://gitlab.com/ifosim/finesse/finesse3/-/issues/691
    model = finesse.Model()
    model.add(fc.Mirror("m1", Rc=0.55))
    model.add(fc.Mirror("m2", Rc=0.55))
    model.connect(model.m1.p1, model.m2.p1, 1)
    model.add(fc.Cavity("cav1", model.m2.p1.o))
    model.add(fc.Laser("l1"))
    model.connect(model.l1.p1, model.m1.p2)
    model.add(fc.DegreeOfFreedom("dof_yaw", model.m2.dofs.yaw, +1))
    model.add(fd.AmplitudeDetector("ad_10", model.m2.p1.o, f=model.fsig.ref, n=1, m=0))
    model.modes(maxtem=1)
    model.fsig.f = 1

    actions = fa.Noxaxis()

    modelA = model.deepcopy()
    modelA.add(fc.SignalGenerator("siggen", modelA.m2.mech.yaw, 1, 1))
    A = modelA.run(actions)

    modelB = model.deepcopy()
    modelB.add(fc.SignalGenerator("siggen", modelB.dof_yaw.AC.i, 1, 1))
    B = modelB.run(actions)

    assert np.allclose(A["ad_10"], B["ad_10"])
