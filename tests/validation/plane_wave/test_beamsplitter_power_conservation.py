import pytest
import finesse
from numpy.testing import assert_allclose


@pytest.fixture
def model():
    kat = finesse.Model()
    kat.parse_legacy(
        """
    l i1 1 0 0 nlaser
    s sin 0 nlaser nBS1

    bs BS 0.5 0.5 0 0 nBS1 nBS2 nBS3 nAS
    s sX 0 1 nBS3 nX
    s sY 0 1 nBS2 nY

    m mX 1 0 0 nX dump
    m mY 1 0 0 nY dump

    pd PIN nlaser*
    pd PREFL nlaser
    pd PAS nAS

    xaxis BS phi lin 0 1000 10
    yaxis lin abs:deg

    maxtem off
    """
    )
    return kat

@pytest.mark.parametrize("f",(0, 0.001, 1e15))
@pytest.mark.parametrize("angle",(0, -89, 45))
@pytest.mark.parametrize("nr",(1, 1.45))
@pytest.mark.parametrize("phi",(0, 1, 1130123.3))
@pytest.mark.parametrize("flag",(True, False))
def test_power_conservation(model, f, angle, nr, phi, flag):
    model.phase_config.V2_TRANSMISSION_PHASE = flag
    model.i1.f = f
    model.BS.alpha = angle
    model.BS.phi = phi
    model.spaces.sX.nr = nr
    model.spaces.sY.nr = nr
    out = model.run()
    assert_allclose(out["PREFL"] + out["PAS"], out["PIN"], rtol=1e-14, atol=1e-14)