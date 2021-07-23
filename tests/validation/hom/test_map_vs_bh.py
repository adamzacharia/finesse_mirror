import numpy as np
import finesse
from finesse.knm.maps import Map


def test_bh_map_tilt():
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
    disp_map = 100e-9 * X + 33e-9 * Y
    model.m2.reflection_map = Map(x, y, displacement=disp_map)

    out_map = model.run()

    # Switch off maps and use BH
    model.m1.reflection_map = None
    model.m2.reflection_map = None
    model.m2.xbeta = 100e-9
    model.m2.ybeta = 33e-9
    out_bh = model.run()

    assert abs(out_map["P"] - out_bh["P"]).max() < 1e-9
    assert abs(out_map["A00"] - out_bh["A00"]).max() < 1e-10
    assert abs(out_map["A10"] - out_bh["A10"]).max() < 1e-10
    assert abs(out_map["A01"] - out_bh["A01"]).max() < 1e-10
