"""Model path tracing tests."""

from unittest import TestCase

from networkx.exception import NetworkXNoPath

from finesse import Model
from finesse.components import Beamsplitter, Laser, Mirror

class PathTracingTestCase(TestCase):
    """Path finding tests."""
    def setUp(self):
        self.reset()

    def reset(self):
        """Reset model."""
        self.model = Model()

    def test_fullpath_laser_to_mirror(self):
        """Test path finding from a single laser to a single mirror."""
        # TODO: change to use chain call below when chain works again
        #       => although might be worth just using add and connect for
        #          these tests anyway as the unit tests for Model.chain may
        #          need to use model.full_path
        #self.model.chain(Laser("L0"), 1.0, Mirror("M"))
        self.model.add([Laser("L0"), Mirror("M")])
        self.model.connect(self.model.L0.n1, self.model.M.n1)

        # transmitted through mirror
        result_transmit = self.model.full_path(self.model.L0.n1.o, self.model.M.n2.o)
        target_transmit = [
            (self.model.L0.n1.o, self.model.L0.n1.o.attached_space),
            (self.model.M.n1.i, self.model.M),
            (self.model.M.n2.o, None)
        ]
        self.assertListEqual(result_transmit, target_transmit)

        # reflected from mirror
        result_reflect = self.model.full_path(self.model.L0.n1.o, self.model.M.n1.o)
        target_reflect = [
            (self.model.L0.n1.o, self.model.L0.n1.o.attached_space),
            (self.model.M.n1.i, self.model.M),
            (self.model.M.n1.o, self.model.L0.n1.o.attached_space)
        ]
        self.assertListEqual(result_reflect, target_reflect)

        # impossible path
        self.assertRaises(
            NetworkXNoPath,
            callable=self.model.full_path,
            args=(self.model.L0.n1.o, self.model.M.n2.i)
        )

    def test_fullpath_fabry_perot(self):
        """Test path finding from a single laser to a Fabry-Perot cavity."""
        self.model.add([Laser("L0"), Mirror("ITM"), Mirror("ETM")])
        self.model.connect(self.model.L0.n1, self.model.ITM.n1)
        self.model.connect(self.model.ITM.n2, self.model.ETM.n1, L=1)

        # transmitted through Fabry-Perot
        result_transmit_all = self.model.full_path(self.model.L0.n1.o, self.model.ETM.n2.o)
        target_transmit_all = [
            (self.model.L0.n1.o, self.model.L0.n1.o.attached_space),
            (self.model.ITM.n1.i, self.model.ITM),
            (self.model.ITM.n2.o, self.model.ITM.n2.o.attached_space),
            (self.model.ETM.n1.i, self.model.ETM),
            (self.model.ETM.n2.o, None)
        ]
        self.assertListEqual(result_transmit_all, target_transmit_all)

        # reflected back to ITM from ETM
        result_half_roundtrip = self.model.full_path(self.model.L0.n1.o, self.model.ITM.n2.i)
        target_half_roundtrip = [
            (self.model.L0.n1.o, self.model.L0.n1.o.attached_space),
            (self.model.ITM.n1.i, self.model.ITM),
            (self.model.ITM.n2.o, self.model.ITM.n2.o.attached_space),
            (self.model.ETM.n1.i, self.model.ETM),
            (self.model.ETM.n1.o, self.model.ETM.n1.o.attached_space),
            (self.model.ITM.n2.i, self.model.ITM)
        ]
        self.assertListEqual(result_half_roundtrip, target_half_roundtrip)

    def test_fullpath_fabry_perot_with_via_nodes(self):
        """Test path finding from a single laser to a Fabry-Perot cavity via specified nodes."""
        self.model.add([Laser("L0"), Mirror("ITM"), Mirror("ETM")])
        self.model.connect(self.model.L0.n1, self.model.ITM.n1)
        self.model.connect(self.model.ITM.n2, self.model.ETM.n1, L=1)

        # full roundtrip
        result_roundtrip = self.model.full_path(
            self.model.L0.n1.o, self.model.ETM.n2.o,
            via_node=self.model.ITM.n2.i
        )
        target_roundtrip = [
            (self.model.L0.n1.o, self.model.L0.n1.o.attached_space),
            (self.model.ITM.n1.i, self.model.ITM),
            (self.model.ITM.n2.o, self.model.ITM.n2.o.attached_space),
            (self.model.ETM.n1.i, self.model.ETM),
            (self.model.ETM.n1.o, self.model.ETM.n1.o.attached_space),
            (self.model.ITM.n2.i, self.model.ITM),
            (self.model.ITM.n2.o, self.model.ITM.n2.o.attached_space),
            (self.model.ETM.n1.i, self.model.ETM),
            (self.model.ETM.n2.o, None)
        ]
        self.assertListEqual(result_roundtrip, target_roundtrip)
