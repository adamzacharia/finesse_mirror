import unittest

from finesse.gaussian import BeamParam
from finesse.parse import KatParser

from pykat import finesse

import tracetestutils as ttu

class TestSimpleTraces(unittest.TestCase):
    def test_laser_mirror(self):
        """Tracing Laser -> Space <-> Mirror with gauss
        command set at Laser."""
        MODEL = r"""
        l L0 1 0 nL0
        s s1 1.0 nL0 nM1
        m M 0.5 0.5 0 nM1 nM2

        attr M Rc 3.3
        """
        kp = KatParser()
        kp.parse(MODEL)
        f3_model = kp.build()
        f3_model.L0.n1.o.q = BeamParam(q=(-0.5+1j))
        f2_model = finesse.kat(kat_code=MODEL)
        f2_model.verbose = False
        f2_model.parse("gauss* g1 L0 nL0 -0.5 1")
        print("RUNNING TEST CASE: test_laser_mirror")
        self.assertTrue(ttu.compare_tracing_results(f3_model, f2_model))

    def test_fabry_perot(self):
        """Tracing Laser -> Space <-> ITM <-> Space <-> ETM with gauss
        command set at Laser and cav command set for ITM<->ETM.
        """
        MODEL = r"""
        l L0 1 0 nL0
        s s1 0.5 nL0 nITM1

        m ITM 0.5 0.5 0 nITM1 nITM2
        s sc 1 nITM2 nETM1
        m ETM 0.5 0.5 0 nETM1 nETM2

        attr ITM Rc -2.5
        attr ETM Rc 2.5

        cav CAV ITM nITM2 ETM nETM1
        """
        kp = KatParser()
        kp.parse(MODEL)
        f3_model = kp.build()
        f3_model.L0.n1.o.q = BeamParam(q=(-0.7+0.8j))
        f2_model = finesse.kat(kat_code=MODEL)
        f2_model.verbose = False
        f2_model.parse("gauss* g1 L0 nL0 -0.7 0.8")
        print("RUNNING TEST CASE: test_fabry_perot")
        self.assertTrue(ttu.compare_tracing_results(f3_model, f2_model))

    def test_fabry_perot_dual_input(self):
        """Tracing Fabry-Perot with two laser inputs at a beam splitter."""
        MODEL = r"""
        l L0 1 0 nL0
        s s1 0.5 nL0 nBS1

        l L1 1 0 nL1
        s s2 0.5 nL1 nBS4

        bs BS 0.5 0.5 0 0 nBS1 nBS2 nBS3 nBS4

        s sx 1.0 nBS3 nITM1

        m ITM 0.5 0.5 0 nITM1 nITM2
        s sc 1.0 nITM2 nETM1
        m ETM 0.5 0.5 0 nETM1 nETM2

        attr ITM Rc -2.5
        attr ETM Rc 2.5

        cav cavX ITM nITM2 ETM nETM1
        """
        kp = KatParser()
        kp.parse(MODEL)
        f3_model = kp.build()
        f3_model.L0.n1.o.q = BeamParam(q=(-2.0+1.4j))
        f3_model.L1.n1.o.q = BeamParam(q=(-2.1+1.3j))
        f2_model = finesse.kat(kat_code=MODEL)
        f2_model.verbose = False
        f2_model.parse("""
        gauss* g1 L0 nL0 -2.0 1.4
        gauss* g2 L1 nL1 -2.1 1.3
        """)
        print("RUNNING TEST CASE: test_fabry_perot_dual_input")
        self.assertTrue(ttu.compare_tracing_results(f3_model, f2_model))

if __name__ == "__main__":
    unittest.main()
