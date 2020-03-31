# pylint: disable=no-member

from unittest import TestCase

import numpy as np

import finesse
import finesse.locks as locks


class SimpleCavityLockTestCase(TestCase):
    """Test cases for locking a Fabry-Perot cavity by
    applying feedback signal to ITM detuning when scanning
    ETM detuning."""

    @classmethod
    def setUpClass(cls):
        M = finesse.Kat()
        M.parse(
            """
        l L0 P=1

        s s0 L0.p1 EOM.p1
        mod EOM 40k 0.3 3
        s s1 EOM.p2 ITM.p1

        m ITM R=0.9 T=0.1
        s sCAV ITM.p2 ETM.p1 L=1200
        m ETM R=0.9 T=0.1

        pd pdh ITM.p1.o [40k] [0]
        pd circ ITM.p2.o

        xaxis &ETM.phi 0 100 400
        """
        )
        cls.model = M.model

        cls.model.add(locks.Lock("z", cls.model.pdh, cls.model.ITM.phi, -10, 1e-8))

        cls.out = M.run()

    def test_feedback_signal(self):
        fb = self.out["z"]
        etm_phis = self.out.x1

        self.assertTrue(np.allclose(fb, etm_phis))

    def test_locked_on_resonance(self):
        circ = self.out["circ"]
        initial = circ[0]  # first point at ETM.phi = 0 so on resonance by def

        self.assertTrue(np.allclose(circ, initial))
