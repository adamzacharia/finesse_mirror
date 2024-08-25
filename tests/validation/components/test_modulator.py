import pytest
import finesse
import numpy as np
from scipy.special import jv
from finesse import Model
from finesse.components import Laser, Modulator
from finesse.detectors import AmplitudeDetector
from finesse.analysis.actions import Xaxis

MAX_MODULATION_ORDER = 5


@pytest.fixture(scope="module")
def modulator_model_out_bessel():
    """Fixture with the results of a model with a modulator with changing modulation
    index.

    See Also
    --------
    3.8.1 in Living Rev Relativ (2016).
    """
    model = Model()
    model.chain(
        Laser("l1", P=1), Modulator("eom1", midx=0, f=40e3, order=5, mod_type="pm")
    )

    for order in range(1, MAX_MODULATION_ORDER + 1):
        f = 40e3 * order
        model.add(AmplitudeDetector(f"bessel{order}", model.eom1.p2.o, f=f))

    return model.run(Xaxis("eom1.midx", "lin", 0, 10, 100))


def test_bessel(modulator_model_out_bessel):
    """Test that the transmitted amplitude as a function of modulation index follows a
    Bessel function."""
    # maxdiff = 0
    # print('')
    for order in range(1, MAX_MODULATION_ORDER + 1):
        mod_data = np.abs(modulator_model_out_bessel[f"bessel{order}"])
        bessel_fcn = np.abs(jv(order, modulator_model_out_bessel.x1))
        # diff = np.max(np.abs(mod_data - bessel_fcn) / np.abs(bessel_fcn))
        # maxdiff = max(maxdiff, diff)
        # print(f'Order: {order}, Relative Difference: {maxdiff}')
        assert np.allclose(mod_data, bessel_fcn)

    # print('Max relative difference: '+str(maxdiff))


def test_carrier_signal_coupling():
    base = finesse.Model()
    base.parse(
        """
        l L0 P=1

        s s0 L0.p1 EOM1.p1

        mod EOM1 f=9M midx=0.1 order=1 mod_type=pm

        pd2 PD2 EOM1.p2.o 9M 0 10
        fsig(10)
        sgen sig L0.amp.i 1 0

        ad icu  EOM1.p1.i fsig.f
        ad ic   EOM1.p1.i 0
        ad icl  EOM1.p1.i -fsig.f

        ad am9u EOM1.p2.o -EOM1.f+fsig.f
        ad am9  EOM1.p2.o -EOM1.f
        ad am9l EOM1.p2.o -EOM1.f-fsig.f

        ad ap9u EOM1.p2.o EOM1.f+fsig.f
        ad ap9  EOM1.p2.o EOM1.f
        ad ap9l EOM1.p2.o EOM1.f-fsig.f

        ad acu  EOM1.p2.o fsig.f
        ad ac   EOM1.p2.o 0
        ad acl  EOM1.p2.o -fsig.f
        """
    )

    sol = base.run()
    fmod = lambda k: ((1j) ** k * jv(k, 0.1))

    assert np.allclose(sol["ac"], fmod(0) * sol["ic"])
    assert np.allclose(sol["acl"], fmod(0) * sol["icl"])
    assert np.allclose(sol["acu"], fmod(0) * sol["icu"])

    assert np.allclose(sol["ap9"], fmod(1) * sol["ic"])
    assert np.allclose(sol["ap9l"], fmod(1) * sol["icl"])
    assert np.allclose(sol["ap9u"], fmod(1) * sol["icu"])

    assert np.allclose(sol["am9"], fmod(-1) * sol["ic"])
    assert np.allclose(sol["am9l"], fmod(-1) * sol["icl"])
    assert np.allclose(sol["am9u"], fmod(-1) * sol["icu"])


def test_yaw_modulator():
    base = finesse.Model()
    base.parse(
        """
        l L0 P=1
        mod EOM1 f=9M midx=0.1 order=1 mod_type=yaw
        """
    )

    base.run()


def test_pitch_modulator():
    base = finesse.Model()
    base.parse(
        """
        l L0 P=1
        mod EOM1 f=9M midx=0.1 order=1 mod_type=pitch
        """
    )

    base.run()
