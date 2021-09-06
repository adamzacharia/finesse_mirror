import numpy as np
import finesse
from finesse.knm import Map
import pytest


def test_bh_map_tilt_cavity_scan():
    model = finesse.Model()
    model.parse(
        """
    l l1 P=1
    m m1 R=0.99 T=0.01 Rc=-1935
    m m2 R=1 T=0 Rc=2245
    link(l1, m1, 3994, m2)
    cav c m2.p1.o
    xaxis(m2.phi, lin, -10, 190, 1000)
    pd P m1.p2.i
    ad A00 m1.p2.i n=0 m=0 f=0
    ad A10 m1.p2.i n=1 m=0 f=0
    ad A01 m1.p2.i n=0 m=1 f=0
    modes(maxtem=2)
    """
    )

    model.beam_trace()  # initial trace to get beam sizes for maps
    qx = model.m2.p1.i.qx
    qy = model.m2.p1.i.qy
    x = np.linspace(-4 * qx.w, 4 * qx.w, 201)
    y = np.linspace(-4 * qy.w, 4 * qy.w, 200)
    X, Y = np.meshgrid(x, y)
    disp_map = -100e-9 * X + -33e-9 * Y
    model.m2.surface_map = Map(x, y, displacement=disp_map)

    out_map = model.run()

    # Switch off maps and use BH
    model.m1.surface_map = None
    model.m2.surface_map = None
    model.m2.xbeta = 100e-9
    model.m2.ybeta = 33e-9
    out_bh = model.run()

    assert abs(out_map["P"] - out_bh["P"]).max() < 1e-9
    assert abs(out_map["A00"] - out_bh["A00"]).max() < 1e-10
    assert abs(out_map["A10"] - out_bh["A10"]).max() < 1e-10
    assert abs(out_map["A01"] - out_bh["A01"]).max() < 1e-10


def test_prism_tilt():
    """Tilt prism to get beam displacement."""
    model = finesse.Model()
    model.parse(
        """
    l l1
    m m1 R=0 T=1
    s sub m1.p2 m2.p1 nr=1.45 L=0.1
    m m2 R=0 T=1
    nothing n
    link(l1, m1)
    link(m2, 0, n)

    fd Et n.p2.o 0

    modes(maxtem=1)
    gauss g1 m2.p2.o w=10e-3 Rc=inf
    """
    )
    x = y = np.linspace(-0.05, 0.05, 1000)
    X, Y = np.meshgrid(x, y)
    Z = -1e-6 * X

    model.m1.surface_map = Map(x, y, displacement=Z)
    model.m2.surface_map = model.m1.surface_map

    out_map = model.run()

    model.m1.surface_map = None
    model.m2.surface_map = None
    model.m1.xbeta = 1e-6
    model.m2.xbeta = 1e-6

    out_bh = model.run()

    assert abs(out_map["Et"] - out_bh["Et"]).max() < 1e-13


@pytest.mark.parametrize("Rc", [100, -100])
def test_RoC_in_map(Rc):
    """A map of R**2/2/Rc should describe the same surface as setting the Rc parameters.

    The map must use the focusing element option so that the full beam propagation is
    done using the map scattering rather than a mix of BH and map
    """
    model = finesse.Model()
    model.parse(
        f"""
    l l1
    m m1 R=1 T=0 Rc={Rc}
    l l2
    link(l1, m1.p1)
    link(l2, m1.p2)

    fd Er1 m1.p1.o 0
    fd Er2 m1.p2.o 0

    modes(maxtem=0)

    gauss g1 m1.p1.i w=10e-3 Rc=m1.Rcx
    """
    )
    x = y = np.linspace(-0.05, 0.05, 1000)
    X, Y = np.meshgrid(x, y)
    R = np.sqrt(X ** 2 + Y ** 2)
    Z = R ** 2 / 2 / model.m1.Rc.mean()

    model.m1.surface_map = Map(x, y, displacement=Z, is_focusing_element=True)

    out_map = model.run()
    # Ensure all power is in HG00
    assert np.allclose(abs(out_map["Er1"][0]), 1)
    assert np.allclose(abs(out_map["Er2"][0]), 1)
