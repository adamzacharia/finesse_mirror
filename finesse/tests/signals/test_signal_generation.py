"""Signal generation tests"""

import unittest

from finesse.parse import KatParser
from finesse.components.node import NodeType
from pykat import finesse
import numpy as np

basekatfile = f"""
    l l1 1 0 n1
    s s1 0 n1 n2
    m m1 1 0 0 n2 n3
    s s2 0 n3 n4
    l l2 2 0 n4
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
    ad ad7 $fs n4*
    ad ad7m $mfs n4*
    ad ad8 $fs n4
    ad ad8m $mfs n4
    noxaxis
    yaxis abs:deg
"""

outputs = ["ad1", "ad1m", "ad2", "ad2m", "ad3", "ad3m", "ad4", "ad4m", "ad5",
           "ad5m", "ad6", "ad6m", "ad7", "ad7m", "ad8", "ad8m"]


class SignalGenerationTestCase(unittest.TestCase):
    """Resettable base test case"""
    def setUp(self):
        self.parser = KatParser()
        self.reset()

    def reset(self):
        self.parser.reset()
        self.parser.parse(basekatfile)
        self.kat = finesse.kat()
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
        for comp in ifo.components:
            for node in comp.nodes:
                if node.type != NodeType.OPTICAL:
                    continue
                for f in signal.frequencies.values():
                    res = signal.out[signal.field(node, f.index)] / np.sqrt(2)
                    f3_results.append(res)
        f3_results = np.array(f3_results)

        # Finesse 2
        self.kat.parse(code)
        out = self.kat.run()
        f2_results = out[outputs]

        # Comparison
        np.testing.assert_allclose(f3_results, f2_results)


class LaserTestCase(SignalGenerationTestCase):
    def test_amplitude_signal(self):
        code = "fsig sig l1 amp 1.3 5 1"
        self.run_test(code)

    def test_phase_signal(self):
        code = "fsig sig l1 phase 1.3 5 1"
        self.run_test(code)

    def test_frequency_signal(self):
        code = "fsig sig l1 freq 1.3 5 1"
        self.run_test(code)
