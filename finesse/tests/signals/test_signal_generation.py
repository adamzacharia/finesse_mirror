"""Signal generation tests"""

import unittest

from finesse.parse import KatParser
from pykat import finesse
import numpy as np

basekatfile = f"""
    l l1 1 0 12 n1
    s s1 0 n1 n2
    m m1 1 0 0 n2 n3
"""

kat2file = """
    ad ad1 $fs n1*
    ad ad1m $mfs n1*
    ad ad2 $fs n1
    ad ad2m $mfs n1
    ad ad3 $fs n2*
    ad ad3m $mfs n2*
    ad ad4 $fs n2
    ad ad4m $mfs n2
    ad ad5 $fs n3*
    ad ad5m $mfs n3*
    ad ad6 $fs n3
    ad ad6m $mfs n3
    noxaxis
    yaxis abs:deg
"""

f2_outputs = ["ad1", "ad1m", "ad2", "ad2m", "ad3", "ad3m",
              "ad4", "ad4m", "ad5", "ad5m", "ad6", "ad6m"]

# TODO: We should really switch over to using ad's for finesse 3 once they're
# done
f3_outputs = ["l1.n1.o", "l1.n1.i", "m1.n1.i", "m1.n1.o", "m1.n2.i", "m1.n2.o"]


class SignalGenerationTestCase(unittest.TestCase):
    """Resettable base test case"""
    def setUp(self):
        self.parser = KatParser()
        self.reset()

    def reset(self):
        self.parser.reset()
        self.parser.parse(basekatfile)
        self.kat = finesse.kat()
        self.kat.verbose = False
        self.kat.parse(basekatfile)
        self.kat.parse(kat2file)

    def run_test(self, code):
        self.reset()

        # Finesse 3
        self.parser.parse(code)
        ifo = self.parser.build()
        ifo.homs.append('00')
        carrier, signal = ifo.build()
        with carrier, signal:
            carrier.run()
            signal.run(carrier)
        f3_results = []
        for node in f3_outputs:
            for f in signal.frequencies.values():
                n = ifo
                for attr in node.split("."):
                    n = getattr(n, attr)
                res = signal.out[signal.field(n, f.index)] / np.sqrt(2)
                f3_results.append(res)
        f3_results = np.array(f3_results)

        # We have to conjugate the results for the lower sideband, as we
        # propagate the conjugated sideband everywhere
        f3_results[1::2] = f3_results[1::2].conj()

        # Finesse 2
        self.kat.parse(code)
        out = self.kat.run()
        f2_results = out[f2_outputs]

        # Comparison
        np.testing.assert_allclose(f3_results, f2_results, rtol=1e-10)


class LaserTestCase(SignalGenerationTestCase):
    def test_laser_amplitude_signal(self):
        code = "fsig sig l1 amp 1.3 40 1"
        self.run_test(code)

    def test_laser_phase_signal(self):
        code = "fsig sig l1 phase 1.3 40 1"
        self.run_test(code)

    def test_laser_frequency_signal(self):
        code = "fsig sig l1 freq 1.3 40 1"
        self.run_test(code)


class MirrorTestCase(SignalGenerationTestCase):
    def test_mirror_phase_signal(self):
        code = """
         attr m1 mass 1
        fsig sig m1 phase 14 23 1
        """
        self.run_test(code)
