"""Kat file parser tests"""

import unittest

from finesse.parse import KatParser


class KatParserTestCase(unittest.TestCase):
    """Resettable kat parser"""
    def setUp(self):
        self.reset()

    def reset(self):
        self.parser = KatParser()


class LaserTestCase(KatParserTestCase):
    def test_laser(self):
        # With phase.
        self.reset()
        self.parser.parse("l l1 1 0 0 n1")
        self.assertDictEqual(self.parser.lasers[0],
                             {"name": "l1", "P": "1", "f": "0", "phase": "0", "node": "n1"})
        # Without phase.
        self.reset()
        self.parser.parse("l l1 1 0 n1")
        self.assertDictEqual(self.parser.lasers[0],
                             {"name": "l1", "P": "1", "f": "0", "phase": None, "node": "n1"})


class SpaceTestCase(KatParserTestCase):
    def test_space(self):
        # With n.
        self.reset()
        self.parser.parse("s s1 1 1.45 n1 n2")
        self.assertDictEqual(self.parser.spaces[0],
                             {"name": "s1", "L": "1", "n": "1.45", "node1": "n1", "node2": "n2"})
        # Without n.
        self.reset()
        self.parser.parse("s s1 1 n1 n2")
        self.assertDictEqual(self.parser.spaces[0],
                             {"name": "s1", "L": "1", "n": None, "node1": "n1", "node2": "n2"})


class MirrorTestCase(KatParserTestCase):
    def test_mirror(self):
        # R / T.
        self.reset()
        self.parser.parse("m m1 0.99 0.01 0 n1 n2")
        self.assertDictEqual(self.parser.mirrors[0],
                             {"name": "m1", "R": "0.99", "T": "0.01",
                              "phi": "0", "node1": "n1", "node2": "n2"})
        # T / Loss.
        self.reset()
        self.parser.parse("m1 m1 0.01 0 0 n1 n2")
        self.assertDictEqual(self.parser.mirrors[0],
                             {"name": "m1", "T": "0.01", "Loss": "0",
                              "phi": "0", "node1": "n1", "node2": "n2"})
        # R / Loss.
        self.reset()
        self.parser.parse("m2 m1 0.99 0 0 n1 n2")
        self.assertDictEqual(self.parser.mirrors[0],
                             {"name": "m1", "R": "0.99", "Loss": "0",
                              "phi": "0", "node1": "n1", "node2": "n2"})


class AmplitudeDetectorTestCase(KatParserTestCase):
    def test_amplitude_detector(self):
        # With mode numbers.
        self.reset()
        self.parser.parse("ad ad1 1 1 0 n1")
        self.assertDictEqual(self.parser.amplitude_detectors[0],
                             {"name": "ad1", "n": "1", "m": "1", "f": "0", "node": "n1"})
        # Without mode numbers.
        self.reset()
        self.parser.parse("ad ad1 0 n1")
        self.assertDictEqual(self.parser.amplitude_detectors[0],
                             {"name": "ad1", "n": None, "m": None, "f": "0", "node": "n1"})


class PhotoDetectorTestCase(KatParserTestCase):
    def test_photo_detector(self):
        # With no demodulation, pd.
        self.reset()
        self.parser.parse("pd pd1 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1", "node": "n1"})
        # With no demodulation, pd0.
        self.reset()
        self.parser.parse("pd0 pd1 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1", "node": "n1"})
        # With 1 demodulation.
        self.reset()
        self.parser.parse("pd1 pd1 100 0 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "node": "n1"})
        # With 1 demodulation and no phase.
        self.reset()
        self.parser.parse("pd1 pd1 100 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100",
                              "node": "n1"})
        # With 2 demodulations.
        self.reset()
        self.parser.parse("pd2 pd1 100 0 200 180 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200", "phase2": "180",
                              "node": "n1"})
        # With 2 demodulations and no phase.
        self.reset()
        self.parser.parse("pd2 pd1 100 0 200 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200",
                              "node": "n1"})
        # With 3 demodulations.
        self.reset()
        self.parser.parse("pd3 pd1 100 0 200 180 300 90 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200", "phase2": "180",
                              "f3": "300", "phase3": "90",
                              "node": "n1"})
        # With 3 demodulations and no phase.
        self.reset()
        self.parser.parse("pd3 pd1 100 0 200 180 300 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200", "phase2": "180",
                              "f3": "300",
                              "node": "n1"})
        # With 4 demodulations.
        self.reset()
        self.parser.parse("pd4 pd1 100 0 200 180 300 90 400 45 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200", "phase2": "180",
                              "f3": "300", "phase3": "90",
                              "f4": "400", "phase4": "45",
                              "node": "n1"})
        # With 4 demodulations and no phase.
        self.reset()
        self.parser.parse("pd4 pd1 100 0 200 180 300 90 400 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200", "phase2": "180",
                              "f3": "300", "phase3": "90",
                              "f4": "400",
                              "node": "n1"})
        # With 5 demodulations.
        self.reset()
        self.parser.parse("pd5 pd1 100 0 200 180 300 90 400 45 500 22.5 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200", "phase2": "180",
                              "f3": "300", "phase3": "90",
                              "f4": "400", "phase4": "45",
                              "f5": "500", "phase5": "22.5",
                              "node": "n1"})
        # With 5 demodulations and no phase.
        self.reset()
        self.parser.parse("pd5 pd1 100 0 200 180 300 90 400 45 500 n1")
        self.assertDictEqual(self.parser.photo_detectors[0],
                             {"name": "pd1",
                              "f1": "100", "phase1": "0",
                              "f2": "200", "phase2": "180",
                              "f3": "300", "phase3": "90",
                              "f4": "400", "phase4": "45",
                              "f5": "500",
                              "node": "n1"})


class MultilineTestCase(KatParserTestCase):
    def test_multiline(self):
        self.reset()
        self.parser.parse("""
            l l1 1 0 0 n1
            s s1 1 n1 n2
            m m1 1 0 0 n2 n3
        """)
        self.assertDictEqual(self.parser.lasers[0],
                             {"name": "l1", "P": "1", "f": "0", "phase": "0", "node": "n1"})
        self.assertDictEqual(self.parser.spaces[0],
                             {"name": "s1", "L": "1", "n": None, "node1": "n1", "node2": "n2"})
        self.assertDictEqual(self.parser.mirrors[0],
                             {"name": "m1", "R": "1", "T": "0",
                              "phi": "0", "node1": "n2", "node2": "n3"})

    def test_multiline_split(self):
        """Test with two calls to parser"""
        self.reset()
        self.parser.parse("""
            l l1 1 0 0 n1
            s s1 1 n1 n2
        """)
        self.parser.parse("m m1 1 0 0 n2 n3")
        self.assertDictEqual(self.parser.lasers[0],
                             {"name": "l1", "P": "1", "f": "0", "phase": "0", "node": "n1"})
        self.assertDictEqual(self.parser.spaces[0],
                             {"name": "s1", "L": "1", "n": None, "node1": "n1", "node2": "n2"})
        self.assertDictEqual(self.parser.mirrors[0],
                             {"name": "m1", "R": "1", "T": "0",
                              "phi": "0", "node1": "n2", "node2": "n3"})
