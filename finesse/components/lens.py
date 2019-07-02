"""
Transmissive optical components which focus or disperse light beams.
"""

import numpy as np

from finesse.knm import run_bayer_helms, knm_phase
from finesse.utilities.maths import apply_ABCD as apply

from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType

class Lens(Connector):
    """
    A class representing a thin lens optical component with
    an associated focal length.
    """
    def __init__(self, name, f=np.inf):
        """Constructs a new `Lens` instance with the specified
        properties.

        Parameters
        ----------
        name : str
            Name of newly created `Lens` instance.

        f : float, optional
            Focal length of the lens in metres, defaults
            to infinity.
        """
        super().__init__(name)

        self.f = f

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node('i', NodeDirection.INPUT)
        self.p1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node('i', NodeDirection.INPUT)
        self.p2._add_node('o', NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(self.p1.i, self.p2.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p2.i, self.p1.o,
                                     interaction_type=InteractionType.TRANSMISSION)

    @property
    def f(self):
        """The focal length in metres.

        :getter: Returns the focal length of the lens (in metres).
        :setter: Sets the focal length of the lens.
        """
        return self.__f

    @f.setter
    def f(self, value):
        if not value > 0.0:
            raise ValueError("Focal length of lens must be positive, non-zero.")
        self.__f = value
        self._recompute_abcd = True
        if self.has_model:
            self._model._retrace_required = True

    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of the lens. This is
        given by,

        .. math::
            M = \begin{pmatrix}
                    1 & 0 \\
                    -\frac{1}{f} & 1
                \end{pmatrix},

        where :math:`f` is the focal length of the lens.

        Parameters
        ----------
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        direction: str, optional
            Direction of ABCD matrix computation, default is 'x'.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        self._ABCD_prechecks(from_node, to_node)

        return np.matrix(
            [
                [1.0, 0.0],
                [-1.0/self.__f, 1.0]
            ]
        )

    def _on_build(self, sim):
        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)
        # TODO (sjr) K12, K21 initialisations should only happen once
        self.K12 = np.eye(Nhoms, dtype=np.complex128)
        self.K21 = np.eye(Nhoms, dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        for freq in sim.frequencies:
            sim[(self, "p1.i->p2.o", freq, freq)][:] = self.__I
            sim[(self, "p2.i->p1.o", freq, freq)][:] = self.__I

    def _make_singular_knm_matrix(
        self, sim,
        qx1, qy1, qx2, qy2,
        nr, direction,
        phase
    ):
        if direction == 1:
            run_bayer_helms(
                self.K12,
                qx1, qy1, qx2, qy2,
                0.0, 0.0,
                nr,
                sim.homs,
                sim.model.lambda0,
                phase
            )
        elif direction == 2:
            run_bayer_helms(
                self.K21,
                qx1, qy1, qx2, qy2,
                0.0, 0.0,
                nr,
                sim.homs,
                sim.model.lambda0,
                phase
            )

    def _make_knm_matrices(self, sim):
        Nhoms = sim.model.Nhoms

        if not sim.is_modal:
            #self.K12 = np.eye(Nhoms, dtype=np.complex128)
            #self.K21 = np.eye(Nhoms, dtype=np.complex128)
            return

        # get beam parameters...
        node_q_map = sim.model.last_trace.data
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p1i, qy_p1i, _ = node_q_map[self.p1.i]
        qx_p2o, qy_p2o, _ = node_q_map[self.p2.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]

        # ... and refractive indices of spaces attached to lens
        nr1, nr2 = refractive_indices(self.p1, self.p2)

        if nr1 == 0:
            raise ValueError(f"refractive index nr1 zero in _make_knm_matrices of {self}")
        if nr2 == 0:
            raise ValueError(f"refractive index nr2 zero in _make_knm_matrices of {self}")

        # compute propagations of q -> q' for each coupling
        # to be used as the input bases for computing knm
        qx_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'x'), qx_p1i, nr1, nr2)
        qy_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'y'), qy_p1i, nr1, nr2)
        qx_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'x'), qx_p2i, nr2, nr1)
        qy_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'y'), qy_p2i, nr2, nr1)

        # compute the phase of k_0000 on transmission from port 1 to port 2
        phase_12 = knm_phase(
            0, 0, 0, 0, # (0, 0) -> (0, 0)
            qx_p1i_ptrns, qy_p1i_ptrns,
            qx_p2o, qy_p2o,
            0.0, 0.0, # zero misalignment as we're in a space
            nr2,
            sim.model.lambda0
        )

        # compute the phase of k_0000 on transmission from port 2 to port 1
        phase_21 = knm_phase(
            0, 0, 0, 0, # (0, 0) -> (0, 0)
            qx_p2i_ptrns, qy_p2i_ptrns,
            qx_p1o, qy_p1o,
            0.0, 0.0, # zero misalignment as we're in a space
            nr1,
            sim.model.lambda0
        )

        T12 = 1
        T21 = 2

        # K12
        self._make_singular_knm_matrix(
            sim, qx_p1i_ptrns, qy_p1i_ptrns, qx_p2o, qy_p2o,
            nr2, T12, phase_12
        )

        # K21
        self._make_singular_knm_matrix(
            sim, qx_p2i_ptrns, qy_p2i_ptrns, qx_p1o, qy_p1o,
            nr1, T21, phase_21
        )
