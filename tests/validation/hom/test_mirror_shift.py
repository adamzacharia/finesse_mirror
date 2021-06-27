"""Tests for tranversal displacements of mirrors."""

import pytest

import numpy as np
import finesse
from finesse import Model


@pytest.fixture()
def mirror_model():
    IFO = finesse.Model()
    IFO.parse(
        """
    l L0 P=1
    m M R=1 T=0
    link(L0, M)

    gauss gL0 L0.p1.o w0=1m z=0
    modes(maxtem=1)
    """
    )
    return IFO


@pytest.mark.parametrize("dx", (0, 1e-9, 3.33e-6, -7.2e-8))
@pytest.mark.parametrize("dy", (0, 1e-9, -8.44e-7, 5.55e-9))
@pytest.mark.parametrize("w0", (1e-3, 3.47e-4, 8.59e-2))
def test_mirror_shift_mode_content(mirror_model: Model, dx, dy, w0):
    """Test 00, 01, 10 mode content on reflection from tranversally shifted mirror."""
    IFO = mirror_model

    # Shift mirror by (dx, dy)
    IFO.M.dx = dx
    IFO.M.dy = dy

    # Set waist size of beam
    IFO.gL0.w0x = w0
    IFO.gL0.w0y = w0

    # Detect 00 mode content on reflection
    IFO.parse("ad a00 M.p1.o f=0 n=0 m=0")
    out = IFO.run()
    q = IFO.M.p1.o.qx

    # 10, 01 mode amplitude should scale as delta over waist size
    a10 = IFO.M.dx / q.w0
    a01 = IFO.M.dy / q.w0

    # Power in 00 should be 1 - (power in 01, 10 modes)
    expect = 1 - a10 ** 2 - a01 ** 2
    P00 = abs(out["a00"]) ** 2
    assert P00 == pytest.approx(expect)


@pytest.mark.parametrize("dx", (50e-6, 3.33e-5, -87.2e-6, -9.9e-5))
def test_mirror_shift_x_coordinates(mirror_model: Model, dx):
    """Test affect on position of central beam intensity on reflection from mirror
    shifted in x-direction."""
    IFO = mirror_model

    # Shift mirror by (dx, 0)
    IFO.M.dx = dx

    # Detect field distribution in tangential plane on reflection
    # TODO (sjr) Also detect transmitted field distribution
    IFO.parse("ccdline slice M.p1.o xlim=1 npts=99")
    out = IFO.run()

    # Shifting mirror one way in x-direction should result in reflected
    # beam "moving" to the left of original optical axis (facing mirror).
    # This is due to LH coordinate system when traversing with beam and RH
    # coordinate system when applying transversal shifts at surfaces.
    xpeak = IFO.slice.xdata[np.argmax(out["slice"])]
    assert np.sign(xpeak) == np.sign(dx)


@pytest.mark.parametrize("dy", (50e-6, 3.33e-5, -87.2e-6, -9.9e-5))
def test_mirror_shift_y_coordinates(mirror_model: Model, dy):
    """Test affect on position of central beam intensity on reflection from mirror
    shifted in x-direction."""
    IFO = mirror_model

    # Shift mirror by (0, dy)
    IFO.M.dy = dy

    # Detect field distribution in tangential plane on reflection
    # TODO (sjr) Also detect transmitted field distribution
    IFO.parse("ccdline slice M.p1.o ylim=1 npts=99")
    out = IFO.run()

    # Shifting mirror one way in y-direction should result in reflected
    # beam "moving" down relative to original optical axis. This is due to y-axis in
    # both LH and RH coordinate systems (beam and surface, respectively) pointing
    # in the same direction.
    ypeak = IFO.slice.ydata[np.argmax(out["slice"])]
    assert np.sign(ypeak) != np.sign(dy)
