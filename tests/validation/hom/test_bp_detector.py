import numpy as np
from numpy.testing import assert_allclose
import pytest
from finesse import Model
from finesse.analysis import x2axis


@pytest.fixture()
def simple_laser_model():
    IFO = Model()
    IFO.parse(
        """
    l L0 P=1
    s s0 L0.p1 END.p1
    nothing END

    gauss gL0 L0.p1.o w0=1m z=0
    """
    )

    return IFO


@pytest.mark.parametrize("target", ("w", "rc", "s"))
@pytest.mark.parametrize("lambda0", (1064e-9, 1550e-9))
@pytest.mark.parametrize("direction", ("x", "y", "xy"))
def test_beamsizes_rocs_defocuses(
    simple_laser_model: Model, target, lambda0, direction
):
    """Test detection of beam size, RoC and defocus as function of w0 and z of the input
    beam parameter, against analytics."""
    IFO = simple_laser_model
    IFO.lambda0 = lambda0
    if direction == "xy":
        IFO.parse(f"bp L0_{target}x {target} L0.p1.o x")
        IFO.parse(f"bp L0_{target}y {target} L0.p1.o y")

        # Set up sagittal plane w0, z to track tangential plane
        IFO.gL0.w0y = IFO.gL0.w0x.ref
        IFO.gL0.zy = IFO.gL0.zx.ref
        d = "x"
    else:
        IFO.parse(f"bp L0_{target} {target} L0.p1.o {direction}")
        d = direction

    # Don't want to go through z = 0 to avoid runtime warnings in analytics
    # due to division by zero for RoC at this point
    if target == "rc":
        N = 20
    else:
        N = 21

    w0s = np.linspace(10e-6, 10e-2, N)
    zs = np.linspace(-10, 10, N)

    W0S, ZS = np.meshgrid(w0s, zs)
    ZRS = np.pi * W0S ** 2 / IFO.lambda0

    # w(z) = w0 * sqrt(1 + (z / zr)**2)
    if target == "w":
        expect = W0S * np.sqrt(1 + (ZS / ZRS) ** 2)
    # Rc(z) = z * (1 + (zr / z)**2)
    elif target == "rc":
        expect = ZS * (1 + (ZRS / ZS) ** 2)
    # S(z) = z / (z**2 + zr**2)
    elif target == "s":
        expect = ZS / (ZS ** 2 + ZRS ** 2)

    out = x2axis(
        IFO.reduce_get_attr(f"gL0.w0{d}"),
        "lin",
        w0s[0],
        w0s[-1],
        w0s.size - 1,
        IFO.reduce_get_attr(f"gL0.z{d}"),
        "lin",
        zs[0],
        zs[-1],
        zs.size - 1,
    )
    if direction == "xy":
        psx = out[f"L0_{target}x"].T
        psy = out[f"L0_{target}x"].T

        # Make sure tangential, sagittal plane properties are equal
        assert_allclose(psx, psy)
        ps = psx
    else:
        ps = out[f"L0_{target}"].T

    assert_allclose(ps, expect)
