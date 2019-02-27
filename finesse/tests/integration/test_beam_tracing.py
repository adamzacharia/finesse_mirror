# pylint: disable=no-member

"""Beam tracing test results."""

from collections import OrderedDict

from finesse.components import Beamsplitter, Cavity, Laser, Lens, Mirror, Nothing
from finesse.exceptions import NodeException
from finesse.gaussian import BeamParam
from finesse.utilities import apply_ABCD

from tests import ModelTestCase


class SimpleTracesTestCase(ModelTestCase):
    """Simple beam tracing tests."""
    def test_broken_connection_trace(self):
        """Test beam tracing for a configuration with a broken connection."""
        self.model.add([Laser("L0"), Mirror("M")])
        self.model.L0.n1.o.q = BeamParam(q=(-1 + 1j))
        # don't connect the components - try a beam trace
        self.assertRaises(
            RuntimeError,
            callable=self.model.beam_trace
        )

    def test_laser_to_mirror_trace(self):
        """Test beam tracing for a laser -> mirror configuration with
        a beam parameter set at the laser."""
        m_roc = 2.5
        L0_q = -0.5 + 1j
        self.model.chain(Laser("L0"), 1, Mirror("M", Rc=m_roc))

        # first check that we get an exception when no
        # beam parameters are set anywhere
        self.assertRaises(
            NodeException,
            callable=self.model.beam_trace
        )

        self.model.L0.n1.o.q = L0_q
        result = self.model.beam_trace().data_qx

        # TODO: write generic function to compute the target trace
        # results for any given simple config
        target = OrderedDict()
        target[self.model.L0.n1.o] = BeamParam(q=L0_q)
        target[self.model.L0.n1.i] = -target[self.model.L0.n1.o].conjugate()
        target[self.model.M.n1.i] = apply_ABCD(
            self.model.L0.n1.o.attached_space.ABCD(self.model.L0.n1.o, self.model.M.n1.i),
            target[self.model.L0.n1.o], 1, 1
        )
        target[self.model.M.n1.o] = -target[self.model.M.n1.i].conjugate()
        target[self.model.M.n2.o] = apply_ABCD(
            self.model.M.ABCD(self.model.M.n1.i, self.model.M.n2.o),
            target[self.model.M.n1.i], 1, 1
        )
        target[self.model.M.n2.i] = -target[self.model.M.n2.o].conjugate()

        self.assertDictEqual(result, target)

    def test_fabry_perot_no_cav_trace(self):
        """Test beam tracing for a laser -> mirror -> space -> mirror configuration with
        a beam parameter set at the laser and no cavity object added."""
        m_roc = 2.5
        L0_q = -0.9 + 1.3j
        self.model.chain(Laser("L0"), 0.5, Mirror("ITM", Rc=-m_roc), 1, Mirror("ETM", Rc=m_roc))
        self.model.L0.n1.o.q = L0_q
        result = self.model.beam_trace().data_qx

        # TODO: write generic function to compute the target trace
        # results for any given simple config
        target = OrderedDict()
        # L0 n1
        target[self.model.L0.n1.o] = BeamParam(q=L0_q)
        target[self.model.L0.n1.i] = -target[self.model.L0.n1.o].conjugate()
        # ITM n1
        target[self.model.ITM.n1.i] = apply_ABCD(
            self.model.L0.n1.o.attached_space.ABCD(self.model.L0.n1.o, self.model.ITM.n1.i),
            target[self.model.L0.n1.o], 1, 1
        )
        target[self.model.ITM.n1.o] = -target[self.model.ITM.n1.i].conjugate()
        # ITM n2
        target[self.model.ITM.n2.o] = apply_ABCD(
            self.model.ITM.ABCD(self.model.ITM.n1.i, self.model.ITM.n2.o),
            target[self.model.ITM.n1.i], 1, 1
        )
        target[self.model.ITM.n2.i] = -target[self.model.ITM.n2.o].conjugate()
        # ETM n1
        target[self.model.ETM.n1.i] = apply_ABCD(
            self.model.ITM.n2.o.attached_space.ABCD(self.model.ITM.n2.o, self.model.ETM.n1.i),
            target[self.model.ITM.n2.o], 1, 1
        )
        target[self.model.ETM.n1.o] = -target[self.model.ETM.n1.i].conjugate()
        # ETM n2
        target[self.model.ETM.n2.o] = apply_ABCD(
            self.model.ETM.ABCD(self.model.ETM.n1.i, self.model.ETM.n2.o),
            target[self.model.ETM.n1.i], 1, 1
        )
        target[self.model.ETM.n2.i] = -target[self.model.ETM.n2.o].conjugate()

        self.assertDictEqual(result, target)

    def test_fabry_perot_cav_trace(self):
        """Test beam tracing for a laser -> mirror -> space -> mirror configuration with
        a cavity object added."""
        m_roc = 2.5
        self.model.chain(Laser("L0"), 0.5, Mirror("ITM", Rc=-m_roc), 1, Mirror("ETM", Rc=m_roc))
        self.model.add(Cavity("FPC", self.model.ITM.n2.o, self.model.ITM.n2.i))
        result = self.model.beam_trace().data_qx

        # TODO: write generic function to compute the target trace
        # results for any given simple config
        target = OrderedDict()
        # ITM n2
        target[self.model.ITM.n2.o] = self.model.FPC.eigenmode
        target[self.model.ITM.n2.i] = -target[self.model.ITM.n2.o].conjugate()
        # ETM n1
        target[self.model.ETM.n1.i] = apply_ABCD(
            self.model.ITM.n2.o.attached_space.ABCD(self.model.ITM.n2.o, self.model.ETM.n1.i),
            target[self.model.ITM.n2.o], 1, 1
        )
        target[self.model.ETM.n1.o] = -target[self.model.ETM.n1.i].conjugate()
        # ETM n2
        target[self.model.ETM.n2.o] = apply_ABCD(
            self.model.ETM.ABCD(self.model.ETM.n1.i, self.model.ETM.n2.o),
            target[self.model.ETM.n1.i], 1, 1
        )
        target[self.model.ETM.n2.i] = -target[self.model.ETM.n2.o].conjugate()
        # ITM n1
        target[self.model.ITM.n1.o] = apply_ABCD(
            self.model.ITM.ABCD(self.model.ITM.n2.i, self.model.ITM.n1.o),
            target[self.model.ITM.n2.i], 1, 1
        )
        target[self.model.ITM.n1.i] = -target[self.model.ITM.n1.o].conjugate()
        # L0 n1
        target[self.model.L0.n1.i] = apply_ABCD(
            self.model.ITM.n1.o.attached_space.ABCD(self.model.ITM.n1.o, self.model.L0.n1.i),
            target[self.model.ITM.n1.o], 1, 1
        )
        target[self.model.L0.n1.o] = -target[self.model.L0.n1.i].conjugate()

        self.assertDictEqual(result, target)

    def test_fabry_perot_cav_and_manual_trace(self):
        """Test beam tracing for a laser -> mirror -> space -> mirror configuration with
        a cavity object added and a beam parameter set at the laser."""
        m_roc = 2.5
        L0_q = -1.1 + 1.6j
        self.model.chain(Laser("L0"), 0.5, Mirror("ITM", Rc=-m_roc), 1, Mirror("ETM", Rc=m_roc))
        self.model.L0.n1.o.q = L0_q
        self.model.add(Cavity("FPC", self.model.ITM.n2.o, self.model.ITM.n2.i))
        result = self.model.beam_trace().data_qx

        # TODO: write generic function to compute the target trace
        # results for any given simple config
        target = OrderedDict()
        # L0 n1
        target[self.model.L0.n1.o] = BeamParam(q=L0_q)
        target[self.model.L0.n1.i] = -target[self.model.L0.n1.o].conjugate()
        # ITM n2
        target[self.model.ITM.n2.o] = self.model.FPC.eigenmode
        target[self.model.ITM.n2.i] = -target[self.model.ITM.n2.o].conjugate()
        # ETM n1
        target[self.model.ETM.n1.i] = apply_ABCD(
            self.model.ITM.n2.o.attached_space.ABCD(self.model.ITM.n2.o, self.model.ETM.n1.i),
            target[self.model.ITM.n2.o], 1, 1
        )
        target[self.model.ETM.n1.o] = -target[self.model.ETM.n1.i].conjugate()
        # ETM n2
        target[self.model.ETM.n2.o] = apply_ABCD(
            self.model.ETM.ABCD(self.model.ETM.n1.i, self.model.ETM.n2.o),
            target[self.model.ETM.n1.i], 1, 1
        )
        target[self.model.ETM.n2.i] = -target[self.model.ETM.n2.o].conjugate()
        # ITM n1
        target[self.model.ITM.n1.i] = apply_ABCD(
            self.model.L0.n1.o.attached_space.ABCD(self.model.L0.n1.o, self.model.ITM.n1.i),
            target[self.model.L0.n1.o], 1, 1
        )
        target[self.model.ITM.n1.o] = -target[self.model.ITM.n1.i].conjugate()

        self.assertDictEqual(result, target)
