"""
Dielectric interface type components representing physical mirrors.
"""

import logging

import numpy as np

from finesse.parameter import model_parameter, Rebuild
from finesse.knm import KnmMatrix
from finesse.utilities import refractive_index

from finesse.components.modal.mirror import (
    mirror_fill,
    MirrorWorkspace,
    MirrorConnections,
)
from finesse.components.general import InteractionType, _conn_abcd_return
from finesse.components.surface import Surface
from finesse.components.node import NodeDirection, NodeType

LOGGER = logging.getLogger(__name__)


@model_parameter(
    "R", "Reflectivity", 0.5, Rebuild.PlaneWave, validate="_check_R", setter="set_RTL"
)
@model_parameter(
    "T", "Transmission", 0.5, Rebuild.PlaneWave, validate="_check_T", setter="set_RTL"
)
@model_parameter(
    "L", "Loss", 0.0, Rebuild.PlaneWave, validate="_check_L", setter="set_RTL"
)
@model_parameter("phi", "Phase", 0, Rebuild.PlaneWave, units="degrees")
@model_parameter(
    "Rcx",
    "Radius of curvature (x)",
    np.inf,
    Rebuild.HOM,
    units="m",
    validate="_check_Rc",
    is_geometric=True,
)
@model_parameter(
    "Rcy",
    "Radius of curvature (y)",
    np.inf,
    Rebuild.HOM,
    units="m",
    validate="_check_Rc",
    is_geometric=True,
)
@model_parameter("xbeta", "Misalignment (x)", 0.0, Rebuild.HOM, units="radians")
@model_parameter("ybeta", "Misalignment (y)", 0.0, Rebuild.HOM, units="radians")
class Mirror(Surface):
    """Represents a mirror optical component with associated properties such as reflectivity, \
    tuning and radius of curvature.

    Parameters
    ----------
    name : str
        Name of newly created mirror.

    R : float, optional
        Reflectivity of the mirror; defaults to 0.5.

    T : float, optional
        Transmittance of the mirror; defaults to 0.5.

    L : float, optional
        Loss of the mirror; defaults to 0.0.

    phi : float, optional
        Tuning of the mirror (in degrees); defaults to 0.0.

    Rc : float or container of two floats, optional
        The radius of curvature of the mirror (in metres); defaults to a flat mirror (`Rc=np.inf`).
        Astigmatic mirrors can also be set with `Rc=(Rcx, Rcy)`.

    mass : float, optional
        Mass of the mirror (in kilograms); defaults to ``numpy.inf`` to indicate a fixed surface.

    signal_gain : float, optional
        The gain applied to actuation signal input (in metres / volt), default is 1e-9 (1 nm per
        volt).
    """

    def __init__(
        self,
        name,
        R=None,
        T=None,
        L=None,
        phi=0,
        Rc=np.inf,
        xbeta=0,
        ybeta=0,
        mass=np.inf,
        signal_gain=1e-9,
    ):
        super().__init__(
            name, R, T, L, phi, Rc, xbeta, ybeta, mass, signal_gain, MirrorConnections
        )

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        # Optic to optic couplings
        self._register_node_coupling(
            "P1i_P1o", self.p1.i, self.p1.o, interaction_type=InteractionType.REFLECTION
        )
        self._register_node_coupling(
            "P2i_P2o", self.p2.i, self.p2.o, interaction_type=InteractionType.REFLECTION
        )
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

        # Mirror motion couplings
        self._add_port("mech", NodeType.MECHANICAL)
        self.mech._add_node("z", NodeDirection.OUTPUT)
        self.mech._add_node("yaw", NodeDirection.OUTPUT)
        self.mech._add_node("pitch", NodeDirection.OUTPUT)
        self.mech._add_node("F_z", NodeDirection.INPUT)
        self.mech._add_node("F_yaw", NodeDirection.INPUT)
        self.mech._add_node("F_pitch", NodeDirection.INPUT)

        # Optic to motion couplings
        self._register_node_coupling("P1i_Fz", self.p1.i, self.mech.F_z)
        self._register_node_coupling("P2i_Fz", self.p2.i, self.mech.F_z)
        self._register_node_coupling("P1o_Fz", self.p1.o, self.mech.F_z)
        self._register_node_coupling("P2o_Fz", self.p2.o, self.mech.F_z)
        # motion to optic coupling: phase coupling on reflection
        self._register_node_coupling("Z_P1o", self.mech.z, self.p1.o)
        self._register_node_coupling("Z_P2o", self.mech.z, self.p2.o)

        self.__changing_check = set((self.R, self.T, self.phi, self.xbeta, self.ybeta))

        # Set up symbolic ABCD matrices
        self._resymbolise_ABCDs()

    def _resymbolise_ABCDs(self):
        # -> reflections
        self.__symbolise_ABCD(self.p1.i, self.p1.o, "x")
        self.__symbolise_ABCD(self.p1.i, self.p1.o, "y")
        self.__symbolise_ABCD(self.p2.i, self.p2.o, "x")
        self.__symbolise_ABCD(self.p2.i, self.p2.o, "y")
        # -> transmissions
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "x")
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "y")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "x")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "y")

    def __symbolise_ABCD(self, from_node, to_node, direction):
        if direction == "x":
            Rc = self.Rcx.ref
        else:
            Rc = self.Rcy.ref

        # reflection
        if self.interaction_type(from_node, to_node) == InteractionType.REFLECTION:
            nr = refractive_index(from_node, symbolic=True) or 1

            C = 2 * nr / Rc
            if from_node.port is self.p1:
                C *= -1

        # transmission
        else:
            nr1 = refractive_index(from_node, symbolic=True) or 1
            nr2 = refractive_index(to_node, symbolic=True) or 1

            C = (nr2 - nr1) / Rc
            if from_node.port is not self.p1:
                C *= -1

        M_sym = np.array([[1.0, 0.0], [C, 1.0]])
        M_num = np.array(M_sym, dtype=np.float64)

        self._abcd_matrices[(from_node, to_node, direction)] = (
            M_sym,
            M_num,
        )

    @property
    def abcd11x(self):
        """Numeric ABCD matrix from port 1 to port 1 in the tangential plane.

        Equivalent to ``mirror.ABCD(1, 1, "x")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p1.i, self.p1.o, "x")]
        return M.copy()

    @property
    def abcd11y(self):
        """Numeric ABCD matrix from port 1 to port 1 in the sagittal plane.

        Equivalent to ``mirror.ABCD(1, 1, "y")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p1.i, self.p1.o, "y")]
        return M.copy()

    @property
    def abcd22x(self):
        """Numeric ABCD matrix from port 2 to port 2 in the tangential plane.

        Equivalent to ``mirror.ABCD(2, 2, "x")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p2.i, self.p2.o, "x")]
        return M.copy()

    @property
    def abcd22y(self):
        """Numeric ABCD matrix from port 2 to port 2 in the sagittal plane.

        Equivalent to ``mirror.ABCD(2, 2, "y")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p2.i, self.p2.o, "y")]
        return M.copy()

    @property
    def abcd12x(self):
        """Numeric ABCD matrix from port 1 to port 2 in the tangential plane.

        Equivalent to ``mirror.ABCD(1, 2, "x")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p1.i, self.p2.o, "x")]
        return M.copy()

    @property
    def abcd12y(self):
        """Numeric ABCD matrix from port 1 to port 2 in the sagittal plane.

        Equivalent to ``mirror.ABCD(1, 2, "y")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p1.i, self.p2.o, "y")]
        return M.copy()

    @property
    def abcd21x(self):
        """Numeric ABCD matrix from port 2 to port 1 in the tangential plane.

        Equivalent to ``mirror.ABCD(2, 1, "x")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p2.i, self.p1.o, "x")]
        return M.copy()

    @property
    def abcd21y(self):
        """Numeric ABCD matrix from port 2 to port 1 in the sagittal plane.

        Equivalent to ``mirror.ABCD(2, 1, "y")``.

        :getter: Returns a copy of the (numeric) ABCD matrix for this coupling (read-only).
        """
        _, M = self._abcd_matrices[(self.p2.i, self.p1.o, "y")]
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
        r"""Returns the ABCD matrix of the mirror for the specified coupling.

        In both cases below, the sign of the radius is defined such that :math:`R_c`
        is negative if the centre of the sphere is located in the direction of propagation.

        .. rubric:: Transmission

        .. _fig_abcd_mirror_transmission:
        .. figure:: ../images/abcd_mi.*
            :align: center

        For transmission this is given by,

        .. math::
            M_{t} = \begin{pmatrix}
                        1 & 0 \\
                        \frac{n_2 - n_1}{R_c} & 1
                    \end{pmatrix},

        where :math:`n_2` and :math:`n_1` are the indices of refraction of the spaces
        connected to the mirror and :math:`R_c` is the radius of curvature of the mirror.

        The matrix for transmission in the opposite direction of propagation is identical.

        .. rubric:: Reflection

        .. _fig_abcd_mirror_reflection:
        .. figure:: ../images/abcd_mr.*
            :align: center

        In the case of reflection the matrix is,

        .. math::
            M_{r} = \begin{pmatrix}
                        1 & 0 \\
                        -\frac{2n_1}{R_c} & 1
                    \end{pmatrix}.

        Reflection at the back surface can be described by the same type of matrix by setting
        the :math:`C` element to :math:`C = 2n_2/R_c`.

        See :meth:`.Connector.ABCD` for descriptions of parameters, return values and possible
        exceptions.
        """
        from_node, to_node = self._parse_from_to_nodes(from_node, to_node)
        self.check_coupling(from_node, to_node)

        M_sym, M_num = self._abcd_matrices[(from_node, to_node, direction)]

        return _conn_abcd_return(M_sym, M_num, symbolic, copy, retboth)

    def _get_workspace(self, sim):
        _, is_changing = self._eval_parameters()

        refill = (
            (sim.is_audio and sim.model.fsig.f.is_changing)
            or self in sim.trace_forest.changing_components
            or sim.any_frequencies_changing
            or (len(is_changing) and is_changing.issubset(self.__changing_check))
        )

        ws = MirrorWorkspace(self, sim, refill)
        # This assumes that nr1/nr2 cannot change during a simulation
        ws.nr1 = refractive_index(self.p1) or 1
        ws.nr2 = refractive_index(self.p2) or 1

        ws.set_fill_fn(mirror_fill)
        # Only allocate new memory for scattering matrices for the carrier
        # simulation. Audio simulation will use the carrier Knm matrices.
        if not sim.is_audio:
            self.__allocate_knm_matrices(ws)
        else:
            self.__set_audio_ws_knm_matrix_refs(ws)

        # Initialise the ABCD matrix memory-views
        if sim.is_modal:
            ws.abcd_p1p1_x = self.ABCD(self.p1.i, self.p1.o, "x", copy=False)
            ws.abcd_p1p1_y = self.ABCD(self.p1.i, self.p1.o, "y", copy=False)
            ws.abcd_p2p2_x = self.ABCD(self.p2.i, self.p2.o, "x", copy=False)
            ws.abcd_p2p2_y = self.ABCD(self.p2.i, self.p2.o, "y", copy=False)

            ws.abcd_p1p2_x = self.ABCD(self.p1.i, self.p2.o, "x", copy=False)
            ws.abcd_p1p2_y = self.ABCD(self.p1.i, self.p2.o, "y", copy=False)
            ws.abcd_p2p1_x = self.ABCD(self.p2.i, self.p1.o, "x", copy=False)
            ws.abcd_p2p1_y = self.ABCD(self.p2.i, self.p1.o, "y", copy=False)

        return ws

    def _fill_qnoise_rhs(self, sim):
        if sim.is_modal:
            for freq in sim.frequencies:
                for k in range(sim.nhoms):
                    L1 = self.R * self.K11_loss[k] + self.T * self.K21_loss[k]
                    L2 = self.R * self.K22_loss[k] + self.T * self.K12_loss[k]
                    sim.Mq[sim.field(self.p1.o, freq.index, k)] = (L1 + self.L) / 2
                    sim.Mq[sim.field(self.p2.o, freq.index, k)] = (L2 + self.L) / 2
        else:
            for freq in sim.frequencies:
                sim.Mq[sim.field(self.p1.o, freq.index, 0)] = self.L / 2
                sim.Mq[sim.field(self.p2.o, freq.index, 0)] = self.L / 2

    def __allocate_knm_matrices(self, ws: MirrorWorkspace):
        Is = np.eye(ws.sim.nhoms, dtype=np.complex128)
        losses = np.ones(ws.sim.nhoms)

        for coupling in "11", "12", "21", "22":
            setattr(
                ws,
                f"K{coupling}",
                KnmMatrix(Is.copy(), ws.sim.homs_view, self.name, coupling)
            )
            setattr(ws, f"K{coupling}_loss", losses.copy())

    def __set_audio_ws_knm_matrix_refs(self, ws):
        DC = ws.sim.DC
        DC_workspaces = list(filter(lambda x: x.owner is self, DC.workspaces))
        if not DC_workspaces:
            raise RuntimeError(
                "Bug encountered! Could not find a DC simulation workspace "
                f"associated with Mirror of name {self.name}"
            )
        if len(DC_workspaces) > 1:
            raise RuntimeError(
                "Bug encountered! Found multiple workspaces in the DC simulation "
                f"associated with Mirror of name {self.name}"
            )

        DC_ws = DC_workspaces[0]

        couplings = ["11", "12", "21", "22"]
        for c in couplings:
            setattr(ws, f"K{c}", getattr(DC_ws, f"K{c}"))
            setattr(ws, f"K{c}_loss", getattr(DC_ws, f"K{c}_loss"))
