import numpy as np
import scipy.signal as sig

import finesse
from finesse.utilities import zpk_fresp


def test_zpk_filter():
    model = finesse.Model()
    model.parse(
        """
    # Finesse always expects some optics to be present
    # so we make a laser incident on some photodiode
    l l1 P=1
    readout_dc PD l1.p1.o
    # Amplitude modulate a laser
    sgen sig l1.pwr

    variable R 1
    variable C 1
    zpk ZPK_RC [] [-1/(R*C)]
    link(PD.DC, ZPK_RC)
    ad lpf ZPK_RC.p2.o f=fsig

    fsig(1/(2*pi*R*C))
    """
    )

    sol = model.run()
    # Should always get the 1/sqrt(2) drop at the pole frequency
    # for a single pole filter.
    assert np.allclose(abs(sol["lpf"]), 1 / np.sqrt(2))
    model.ZPK_RC.gain *= 0
    sol = model.run()
    assert np.allclose(abs(sol["lpf"]), 0)
    model.ZPK_RC.gain = 1
    model.ZPK_RC.p = []
    sol = model.run()
    assert np.allclose(abs(sol["lpf"]), 1)
    # Try resetting as symbols
    model.ZPK_RC.p = [-1 / (model.R.ref * model.C.ref)]
    sol = model.run()
    assert np.allclose(abs(sol["lpf"]), 1 / np.sqrt(2))
    # cancel out poles with zeros
    model.ZPK_RC.z = [-1 / (model.R.ref * model.C.ref)]
    model.ZPK_RC.p = [-1 / (model.R.ref * model.C.ref)]
    sol = model.run()
    np.testing.assert_allclose(abs(sol["lpf"]), 1)


def test_zpk_fresp():
    """Tests the finesse zpk frequency response function evaluated on a simple zpk
    filter multiplied by a large number of zeros and divided by the same number of
    identical poles.

    This is tested against the scipy evaluation of the simple filter which cannot handle
    the large number of roots.
    """
    npts = 1000
    z0 = -np.array([0, 1 + 1j, 1 - 1j])
    p0 = -np.array([5 + 1j, 5 - 1j, 30, 15 + 2j, 15 - 2j])
    zs = np.concatenate((z0, np.ones(npts) * 5))
    ps = np.concatenate((p0, np.ones(npts) * 5))
    w = 2 * np.pi * np.geomspace(0.1, 100, 100)
    tf1 = zpk_fresp(zs, ps, 8, w)
    tf2 = sig.freqs_zpk(z0, p0, 8, w)[1]
    np.testing.assert_allclose(tf1, tf2)
