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
from finesse.components.general import Connector, InteractionType, _conn_abcd_return
from finesse.components.node import NodeDirection, NodeType
from finesse.parameter import model_parameter, Rebuild
from finesse.utilities import refractive_index

LOGGER = logging.getLogger(__name__)


@model_parameter(
    "f",
    "Focal length",
    np.inf,
    Rebuild.HOM,
    validate="_check_f",
    units="m",
    is_geometric=True,
)
class Lens(Connector):
    """Represents a thin lens optical component with an associated focal length.

    Notes
    -----
    The specified focal length `f` is only accurate when the lens is attached to spaces with index
    of refraction close to 1. This component exists so that one can use the intuitive focal length
    parameter instead of having to set radii of curvature as with e.g. :class:`.Mirror`.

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
        self.__symbolise_ABCDs("x")
        self.__symbolise_ABCDs("y")

    def _check_f(self, value):
        if value == 0:
            raise ValueError("Focal length of lens must be non-zero.")

        return value

    def _resymbolise_ABCDs(self):
        self.__symbolise_ABCDs("x")
        self.__symbolise_ABCDs("y")

    def __symbolise_ABCDs(self, direction):
        # TODO (sjr) Not using direction currently but will split
        #            into fx, fy soon to support astigmatic lenses
        M_sym = np.array([[1.0, 0.0], [-1.0 / self.f.ref, 1.0]])
        M_num = np.array(M_sym, dtype=np.float64)
        key = (self.p1.i, self.p2.o, direction)
        self._abcd_matrices[key] = ( M_sym, M_num )
        key = (self.p2.i, self.p1.o, direction)
        self._abcd_matrices[key] = ( M_sym, M_num )

    @property
    def abcdx(self):
        """Numeric ABCD matrix in the tangential plane.

        Equivalent to ``lens.ABCD(1, 2, "x")`` and ``lens.ABCD(2, 1, "x")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p1.i, self.p2.o, "x")]
        return M.copy()

    @property
    def abcdy(self):
        """Numeric ABCD matrix in the sagittal plane.

        Equivalent to ``lens.ABCD(2, 1, "y")`` and ``lens.ABCD(2, 1, "y")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p1.i, self.p2.o, "y")]
        return M.copy()

    def ABCD(
        self,
        from_node,
        to_node,
        direction="x",
        symbolic=False,
        copy=True,
        retboth=False,
    ):
        r"""Returns the ABCD matrix of the lens for the specified coupling.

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

        See :meth:`.Connector.ABCD` for descriptions of parameters, return values and possible
        exceptions.
        """
        return super().ABCD(from_node, to_node, direction, symbolic, copy, retboth)

    def actuate_f(self, dioptres, direction=("x", "y")):
        r"""Actuate on the focal length of the lens with a
        specified dioptre shift.

        Sets the focal length to a new value, :math:`f_2`, via,

        .. math::

            f_2 = \frac{1}{d + \frac{1}{f_1}},

        where :math:`f_1` is the current focal length and :math:`d` is the dioptre shift (i.e.
        the `dioptre` argument).

        By default, both focal planes are shifted. To shift, e.g., only the
        tangential plane, specify ``direction="x"``.

        Parameters
        ----------
        dioptres : float
            Shift in lens focal length in dioptres.

        direction : tuple or str, optional; default: ("x", "y")
            Focal plane to shift, defaults to both tangential and sagittal.
        """
        fnew = lambda x: 1 / (dioptres + 1 / x)
        if "x" in direction:  # TODO (sjr) Change to fx
            self.f = fnew(self.f.value)
        if "y" in direction:  # TODO (sjr) Change to fy
            self.f = fnew(self.f.value)

    def _fill_matrix(self, ws):
        for freq in ws.sim.frequencies:
            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P1i_P2o_idx, freq.index, freq.index,
            ) as mat:
                mat[:] = ws.K12.data

            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P2i_P1o_idx, freq.index, freq.index,
            ) as mat:
                mat[:] = ws.K21.data

    def _get_workspace(self, sim):
        _, is_changing = self._eval_parameters()
        refill = self in sim.trace_forest.changing_components or len(is_changing)

        ws = LensWorkspace(self, sim, refill)
        # This assumes that nr1/nr2 cannot change during a simulation
        ws.nr1 = refractive_index(self.p1) or 1
        ws.nr2 = refractive_index(self.p2) or 1

        # Only allocate new memory for scattering matrices for the carrier
        # simulation. Audio simulation will use the carrier Knm matrices.
        if not sim.is_audio:
            self.__allocate_knm_matrices(ws)
        else:
            self.__set_audio_ws_knm_matrix_refs(ws)

        ws.set_fill_fn(self._fill_matrix)

        if sim.is_modal:
            key = (self.p1.i, self.p2.o, "x")
            _, ws.abcd_x = self._abcd_matrices[key]
            key = (self.p1.i, self.p2.o, "y")
            _, ws.abcd_y = self._abcd_matrices[key]

        return ws

    def __allocate_knm_matrices(self, ws: LensWorkspace):
        Is = np.eye(ws.sim.nhoms, dtype=np.complex128)
        ws.K12 = KnmMatrix(Is.copy(), self, kdir="12")
        ws.K21 = KnmMatrix(Is.copy(), self, kdir="21")

    def __set_audio_ws_knm_matrix_refs(self, ws):
        DC = ws.sim.DC
        DC_workspaces = list(filter(lambda x: x.owner is self, DC.workspaces))
        if not DC_workspaces:
            raise RuntimeError(
                "Bug encountered! Could not find a DC simulation workspace "
                f"associated with Lens of name {self.name}"
            )
        if len(DC_workspaces) > 1:
            raise RuntimeError(
                "Bug encountered! Found multiple workspaces in the DC simulation "
                f"associated with Lens of name {self.name}"
            )

        DC_ws = DC_workspaces[0]

        couplings = ["12", "21"]
        for c in couplings:
            setattr(ws, f"K{c}", getattr(DC_ws, f"K{c}"))
