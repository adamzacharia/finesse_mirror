"""
Transmissive optical components which focus or disperse light beams.
"""

import logging

import numpy as np

from finesse.knm import KnmMatrix

from finesse.components.modal.lens import (
    LensWorkspace,
    LensConnections,
)
from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType
from finesse.element import model_parameter, Rebuild
from finesse.utilities import refractive_index

LOGGER = logging.getLogger(__name__)

# from finesse.components.matrixfill import ConnectorWorkspace, Connections


# class LensWorkspace(ConnectorWorkspace):
#    def __init__(self, owner, sim, refill):
#        super().__init__(owner, sim, refill, Connections(sim))


@model_parameter(
    "f",
    np.inf,
    Rebuild.HOM,
    validate="_check_f",
    units="m",
    post_set="_evaluate_abcd_matrices",
)
class Lens(Connector):
    """Represents a thin lens optical component with an associated focal length.

    Notes
    -----
    The specified focal length `f` is only accurate when the lens is attached to spaces with index
    of refraction close to 1. This component exists so that one can use the intuitive focal length
    parameter instead of having to set radii of curvature as with e.g. :class:`Mirror`.

    Parameters
    ----------
    name : str
        Name of newly created lens.

    f : float, optional
        Focal length of the lens in metres; defaults to infinity.
    """

    def __init__(self, name, f=np.inf):
        super().__init__(name, LensConnections)

        self.f = f

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(
            "P1i_P2o",
            self.p1.i,
            self.p2.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P2i_P1o",
            self.p2.i,
            self.p1.o,
            interaction_type=InteractionType.TRANSMISSION,
        )

        # Set up symbolic ABCD matrices
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "x")
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "y")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "x")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "y")

    def _check_f(self, value):
        if np.isclose(value, 0.0):
            raise ValueError("Focal length of lens must be non-zero.")

        return value

    def __symbolise_ABCD(self, from_node, to_node, direction):
        M_sym = np.array([[1.0, 0.0], [-1.0 / self.f.ref, 1.0]])
        M_num = np.array(M_sym, dtype=np.float64)

        self._abcd_matrices[(from_node, to_node, direction)] = M_sym, M_num

    def ABCD(self, from_node, to_node, direction="x", symbolic=False, retboth=False):
        r"""Computes and returns the ABCD matrix of the lens for
        the specified coupling.

        .. _fig_abcd_lens_transmission:
        .. figure:: ../images/abcd_lenst.*
            :align: center

        This is given by,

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
        return super().ABCD(from_node, to_node, direction, symbolic, retboth)

    def _fill_matrix(self, ws):
        for freq in ws.sim.frequencies:
            is_lower_sb = freq.audio_order < 0

            with ws.sim.component_edge_fill3(
                ws.owner_id,
                ws.connections.P1i_P2o_idx,
                freq.index,
                freq.index,
                is_lower_sb,
            ) as mat:
                mat[:] = ws.K12.data

            with ws.sim.component_edge_fill3(
                ws.owner_id,
                ws.connections.P2i_P1o_idx,
                freq.index,
                freq.index,
                is_lower_sb,
            ) as mat:
                mat[:] = ws.K21.data

    def _get_workspace(self, sim):
        _, is_changing = self._eval_parameters()
        # TODO (sjr) Can be smarter than this now -> add check for whether
        #            self is in sim.trace_forest.changing_components
        #            -> need to gather the changing components in TraceForest to do this
        refill = sim.trace_forest.N_trees or len(is_changing)

        ws = LensWorkspace(self, sim, refill)
        # This assumes that nr1/nr2 cannot change during a simulation
        ws.nr1 = refractive_index(self.p1) or 1
        ws.nr2 = refractive_index(self.p2) or 1

        self._allocate_knm_matrices(sim, ws)
        ws.set_fill_fn(self._fill_matrix)

        if sim.is_modal:
            ws.abcd_p1p2_x = self.ABCD(self.p1.i, self.p2.o, "x")
            ws.abcd_p1p2_y = self.ABCD(self.p1.i, self.p2.o, "y")
            ws.abcd_p2p1_x = self.ABCD(self.p2.i, self.p1.o, "x")
            ws.abcd_p2p1_y = self.ABCD(self.p2.i, self.p1.o, "y")

        return ws

    def _allocate_knm_matrices(self, sim, ws: LensWorkspace):
        Is = np.eye(sim.nhoms, dtype=np.complex128)
        ws.K12 = KnmMatrix(Is.copy(), self._model, self, kdir="12")
        ws.K21 = KnmMatrix(Is.copy(), self._model, self, kdir="21")
