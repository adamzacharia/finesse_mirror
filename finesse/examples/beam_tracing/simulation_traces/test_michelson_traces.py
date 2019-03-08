import unittest

from finesse.gaussian import BeamParam
from finesse.parse import KatParser

from pykat import finesse

import tracetestutils as ttu

class TestMichelsonTraces(unittest.TestCase):
    def test_michelson(self):
        """Tracing Michelson interferometer (no arm cavities)."""
        MODEL = r"""
        l L0 1 0 nL0
        s s1 0.5 nL0 nBS1

        bs BS 0.5 0.5 0 0 nBS1 nBS2 nBS3 nBS4

        s sy0 1.0 nBS2 nMY1
        m MY 0.5 0.5 0 nMY1 nMY2
        attr MY Rc 2.5

        s sx0 1.0 nBS3 nMX1
        m MX 0.5 0.5 0 nMX1 nMX2
        attr MX Rc 2.5
        """
        kp = KatParser()
        kp.parse(MODEL)
        f3_model = kp.build()
        f3_model.L0.n1.o.q = BeamParam(q=(-1.2+1.4j))
        f2_model = finesse.kat(kat_code=MODEL)
        f2_model.verbose = False
        f2_model.parse("gauss* g1 L0 nL0 -1.2 1.4")
        print("RUNNING TEST CASE: test_michelson")
        self.assertTrue(ttu.compare_tracing_results(f3_model, f2_model))

    def test_michelson_fabry_perot(self):
        """Tracing Michelson interferometer with arm cavities."""
        MODEL = r"""
        l L0 1 0 nL0
        s s1 0.5 nL0 nBS1

        bs BS 0.5 0.5 0 0 nBS1 nBS2 nBS3 nBS4

        s sy0 1.0 nBS2 nITMY1

        m ITMY 0.5 0.5 0 nITMY1 nITMY2
        s sy 2.0 nITMY2 nETMY1
        m ETMY 0.5 0.5 0 nETMY1 nETMY2

        attr ITMY Rc -2.4
        attr ETMY Rc 2.5

        s sx0 1.0 nBS3 nITMX1

        m ITMX 0.5 0.5 0 nITMX1 nITMX2
        s sx 2.0 nITMX2 nETMX1
        m ETMX 0.5 0.5 0 nETMX1 nETMX2

        attr ITMX Rc -2.5
        attr ETMX Rc 2.5

        cav cavXARM ITMX nITMX2 ETMX nETMX1
        cav cavYARM ITMY nITMY2 ETMY nETMY1
        """
        kp = KatParser()
        kp.parse(MODEL)
        f3_model = kp.build()
        f3_model.L0.n1.o.q = BeamParam(q=(-1.2+1.4j))
        f2_model = finesse.kat(kat_code=MODEL)
        f2_model.verbose = False
        f2_model.parse("gauss* g1 L0 nL0 -1.2 1.4")
        print("RUNNING TEST CASE: test_michelson")
        self.assertTrue(ttu.compare_tracing_results(f3_model, f2_model))

if __name__ == "__main__":
    unittest.main()
