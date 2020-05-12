"""
Optical components representing physical beamsplitters.
"""

import enum
import logging

import numpy as np

from finesse.exceptions import TotalReflectionError
from finesse.element import model_parameter, Rebuild
from finesse.knm import (
    KnmMatrix,
    compute_knm_matrix_bh,
    zero_tem00_phase,
    rev_all_gouy,
    flip_odd_horizontal,
    knm_loss,
)
from finesse.utilities import refractive_index
from finesse.utilities.maths import transform_q

from finesse.components.general import Surface, InteractionType
from finesse.components.modal.beamsplitter import (
    beamsplitter_fill,
    BeamsplitterWorkspace,
    BeamsplitterConnections,
)
from finesse.components.node import NodeDirection, NodeType

LOGGER = logging.getLogger(__name__)


@enum.unique
class KnmBSNodeDirection(enum.IntEnum):
    BS12 = 1
    BS21 = 2
    BS34 = 3
    BS43 = 4
    BS13 = 5
    BS31 = 6
    BS24 = 7
    BS42 = 8


# FIXME (sjr) these have to be repeated currently as the descriptors
#             are not inherited from Surface


@model_parameter("R", 0.5, Rebuild.PlaneWave, validate="_check_R", setter="set_RTL")
@model_parameter("T", 0.5, Rebuild.PlaneWave, validate="_check_T", setter="set_RTL")
@model_parameter("L", 0.0, Rebuild.PlaneWave, validate="_check_L", setter="set_RTL")
@model_parameter("phi", 0, Rebuild.PlaneWave, units="degrees", validate="_check_phi")
@model_parameter(
    "alpha",
    0.0,
    Rebuild.HOM,
    units="degrees",
    validate="_check_alpha",
    post_set="_evaluate_abcd_matrices",
)
@model_parameter(
    "Rcx",
    np.inf,
    Rebuild.HOM,
    units="m",
    validate="_check_Rc",
    post_set="_evaluate_abcd_matrices",
)
@model_parameter(
    "Rcy",
    np.inf,
    Rebuild.HOM,
    units="m",
    validate="_check_Rc",
    post_set="_evaluate_abcd_matrices",
)
@model_parameter("xbeta", 0.0, Rebuild.HOM, units="radians", validate="_check_xbeta")
@model_parameter("ybeta", 0.0, Rebuild.HOM, units="radians", validate="_check_ybeta")
@model_parameter("mass", np.inf, Rebuild.PlaneWave, "")
@model_parameter("signal_gain", 0.0, Rebuild.PlaneWave, "")
class Beamsplitter(Surface):
    """Represents a beamsplitter optical component with associated properties such as reflectivity,
    tuning and angle of incidence.

    Parameters
    ----------
    name : str
        Name of newly created beamsplitter.

    R : float, optional
        Reflectivity of the beamsplitter.

    T : float, optional
        Transmissivity of the beamsplitter.

    L : float, optional
        Loss of the beamsplitter.

    phi : float, optional
        Microscopic tuning of the beamsplitter (in degrees).

    alpha : float, optional
        Angle of incidence (in degrees)

    Rc : float, optional
        Radius of curvature (in metres); defaults to ``numpy.inf`` to indicate a planar surface.

    xbeta, ybeta : float, optional
        Angle of mis-alignment in the interferometer plane (xbeta) and perpendicular to the
        interferometer plane (ybeta), respectively (in radians); defaults to `0`.

    mass : :class:`.parameter`, optional
        Mass of the beamsplitter (in kilograms), defaults to ``numpy.inf`` to indicate a fixed
        surface.

    signal_gain : float, optional
        The gain applied to actuation signal input (in metres / volt). Default is 1e-9 (1 nm per
        volt).
    """

    def __init__(
        self,
        name,
        R=None,
        T=None,
        L=None,
        phi=0,
        alpha=0,
        Rc=np.inf,
        xbeta=0,
        ybeta=0,
        mass=np.inf,
        signal_gain=1e-9,
    ):
        # NOTE this is needed (for now) as it is used in _check_phi which is currently called
        #      in Surface constructor when initialising phi value
        self._cos_alpha = 1
        self._cos_alpha_2 = 1

        super().__init__(
            name,
            R,
            T,
            L,
            phi,
            Rc,
            xbeta,
            ybeta,
            mass,
            signal_gain,
            BeamsplitterConnections,
        )

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p3", NodeType.OPTICAL)
        self.p3._add_node("i", NodeDirection.INPUT)
        self.p3._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p4", NodeType.OPTICAL)
        self.p4._add_node("i", NodeDirection.INPUT)
        self.p4._add_node("o", NodeDirection.OUTPUT)

        # optic to optic couplings => reflections
        self._register_node_coupling(
            "P1i_P2o", self.p1.i, self.p2.o, interaction_type=InteractionType.REFLECTION
        )
        self._register_node_coupling(
            "P2i_P1o", self.p2.i, self.p1.o, interaction_type=InteractionType.REFLECTION
        )
        self._register_node_coupling(
            "P3i_P4o", self.p3.i, self.p4.o, interaction_type=InteractionType.REFLECTION
        )
        self._register_node_coupling(
            "P4i_P3o", self.p4.i, self.p3.o, interaction_type=InteractionType.REFLECTION
        )
        # optic to optic couplings => transmissions
        self._register_node_coupling(
            "P1i_P3o",
            self.p1.i,
            self.p3.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P2i_P4o",
            self.p2.i,
            self.p4.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P3i_P1o",
            self.p3.i,
            self.p1.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P4i_P2o",
            self.p4.i,
            self.p2.o,
            interaction_type=InteractionType.TRANSMISSION,
        )

        # mirror motion couplings
        self._add_port("mech", NodeType.MECHANICAL)
        self.mech._add_node("z")

        # Signal input
        self._add_port("phase_sig", NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling("SIGPHS_Z", self.phase_sig.i, self.mech.z)

        # optic to motion couplings
        self._register_node_coupling("P1i_Z", self.p1.i, self.mech.z)
        self._register_node_coupling("P2i_Z", self.p2.i, self.mech.z)
        self._register_node_coupling("P3i_Z", self.p3.i, self.mech.z)
        self._register_node_coupling("P4i_Z", self.p4.i, self.mech.z)
        self._register_node_coupling("P1o_Z", self.p1.o, self.mech.z)
        self._register_node_coupling("P2o_Z", self.p2.o, self.mech.z)
        self._register_node_coupling("P3o_Z", self.p3.o, self.mech.z)
        self._register_node_coupling("P4o_Z", self.p4.o, self.mech.z)
        # motion to optic couplings: phase coupling on reflection
        self._register_node_coupling("Z_P1o", self.mech.z, self.p1.o)
        self._register_node_coupling("Z_P2o", self.mech.z, self.p2.o)
        self._register_node_coupling("Z_P3o", self.mech.z, self.p3.o)
        self._register_node_coupling("Z_P4o", self.mech.z, self.p4.o)

        # NOTE (pjj) temporarily moved after add_port, as validator depends on ports
        #            being present. Same fix as below.
        self.alpha = alpha
        # NOTE (sjr) temporary fix to avoid angle_changed being True when initialising
        #            a Beamsplitter with non-zero alpha
        #            -> need to fix this in general for all model parameters by only calling
        #               the validator when performing an analysis / scan
        self._angle_changed = False
        self.__changing_check = set((self.R, self.T, self.phi, self.alpha))

        # Set up symbolic ABCD matrices
        self._resymbolise_ABCDs()

    def _check_alpha(self, value):
        self._cos_alpha = np.cos(np.radians(value))
        nr1 = refractive_index(self.p1) or refractive_index(self.p2) or 1
        nr2 = refractive_index(self.p3) or refractive_index(self.p4) or 1
        self._cos_alpha_2 = np.cos(np.arcsin(nr1 / nr2 * np.sin(np.radians(value))))
        self._angle_changed = True

        return value

    def _resymbolise_ABCDs(self):
        # -> reflections
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "x")
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "y")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "x")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "y")
        self.__symbolise_ABCD(self.p3.i, self.p4.o, "x")
        self.__symbolise_ABCD(self.p3.i, self.p4.o, "y")
        self.__symbolise_ABCD(self.p4.i, self.p3.o, "x")
        self.__symbolise_ABCD(self.p4.i, self.p3.o, "y")
        # -> transmissions
        self.__symbolise_ABCD(self.p1.i, self.p3.o, "x")
        self.__symbolise_ABCD(self.p1.i, self.p3.o, "y")
        self.__symbolise_ABCD(self.p3.i, self.p1.o, "x")
        self.__symbolise_ABCD(self.p3.i, self.p1.o, "y")
        self.__symbolise_ABCD(self.p2.i, self.p4.o, "x")
        self.__symbolise_ABCD(self.p2.i, self.p4.o, "y")
        self.__symbolise_ABCD(self.p4.i, self.p2.o, "x")
        self.__symbolise_ABCD(self.p4.i, self.p2.o, "y")

    def __symbolise_ABCD(self, from_node, to_node, direction):
        if direction == "x":
            Rc = self.Rcx.ref
        else:
            Rc = self.Rcy.ref

        alpha = self.alpha.ref

        # choose np ufuncs for compatibility with Symbol objects
        radians = np.radians
        sin = np.sin
        cos = np.cos
        asin = np.arcsin

        nr1 = refractive_index(from_node, symbolic=True) or 1
        nr2 = refractive_index(to_node, symbolic=True) or 1

        alpha1 = radians(alpha)
        # we get alpha2 from Snell's law
        if from_node.port is self.p3 or from_node.port is self.p4:
            sin_alpha2 = (nr2 / nr1) * sin(alpha1)
        else:
            sin_alpha2 = (nr1 / nr2) * sin(alpha1)

        if abs(float(sin_alpha2)) > 1:
            msg = (
                f"Total reflection in beam splitter {self.name} for "
                f"{from_node.full_name} -> {to_node.full_name} in plane {direction}."
            )
            tr = TotalReflectionError(msg, from_node, to_node)
            self._abcd_matrices[(from_node, to_node, direction)] = None, tr
            return

        alpha2 = asin(sin_alpha2)

        A = 1.0
        D = 1.0
        # reflection
        if self.interaction_type(from_node, to_node) == InteractionType.REFLECTION:
            if from_node.port is self.p1 or from_node.port is self.p2:
                if direction == "x":
                    C = -2 * nr1 / (Rc * cos(alpha1))
                else:
                    C = -2 * nr1 * cos(alpha1) / Rc
            else:
                if direction == "x":
                    C = 2 * nr2 / (Rc * cos(alpha2))
                else:
                    C = 2 * nr2 * cos(alpha2) / Rc

        # transmission
        else:
            cos_alpha1 = cos(alpha1)
            cos_alpha2 = cos(alpha2)
            delta_n = (nr2 * cos_alpha2 - nr1 * cos_alpha1) / (cos_alpha1 * cos_alpha2)
            C = delta_n / Rc

            if direction == "x":
                A = cos_alpha2 / cos_alpha1
                D = cos_alpha1 / cos_alpha2
                if from_node.port is self.p3 or from_node.port is self.p4:
                    A = 1 / A
                    D = 1 / D

        M_sym = np.array([[A, 0.0], [C, D]])
        M_num = np.array(M_sym, dtype=np.float64)

        self._abcd_matrices[(from_node, to_node, direction)] = M_sym, M_num

    def ABCD(self, from_node, to_node, direction="x", symbolic=False):
        r"""Computes and returns the ABCD matrix of the beam splitter for
        the specified coupling.

        The matrices for transmission and reflection are different for
        the sagittal and tangential planes (:math:`M_s` and :math:`M_t`),
        as shown below.

        .. rubric:: Transmission

        .. _fig_abcd_bs_transmission:
        .. figure:: ../images/abcd_bst.*
            :align: center

        For the tangential plane (`direction = 'x'`),

        .. math::
            M_t = \begin{pmatrix}
                        \frac{\cos{\alpha_2}}{\cos{\alpha_1}} & 0 \\
                        \frac{\Delta n}{R_c} & \frac{\cos{\alpha_1}}{\cos{\alpha_2}}
                    \end{pmatrix},

        and for the sagittal plane (`direction = 'y'`),

        .. math::
            M_s = \begin{pmatrix}
                        1 & 0 \\
                        \frac{\Delta n}{R_c} & 1
                    \end{pmatrix},

        where :math:`\alpha_1` is the angle of incidence of the beam splitter and
        :math:`\alpha_2` is given by Snell's law (:math:`n_1\sin{\alpha_1} =
        n_2\sin{\alpha_2}`). The quantity :math:`\Delta n` is given by,

        .. math::
            \Delta_n = \frac{n_2 \cos{\alpha_2} - n_1 \cos{\alpha_1}}{
                \cos{\alpha_1} \cos{\alpha_2}
                }.

        If the direction of propagation is reversed such that the radius of curvature
        of the beam splitter is in this direction, then the elements :math:`A` and
        :math:`D` of the tangential matrix (:math:`M_t`) are swapped.

        .. rubric:: Reflection

        .. _fig_abcd_bs_reflection:
        .. figure:: ../images/abcd_bsr.*
            :align: center

        The reflection at the front surface of the beam splitter is given by,

        .. math::
            M_t = \begin{pmatrix}
                        1 & 0 \\
                        -\frac{2n_1}{R_c \cos{\alpha_1}} & 1
                    \end{pmatrix},

        for the tangential plane, and,

        .. math::
            M_s = \begin{pmatrix}
                        1 & 0 \\
                        -\frac{2n_1 \cos{\alpha_2}}{R_c} & 1
                    \end{pmatrix},

        for the sagittal plane.

        At the back surface :math:`R_c \rightarrow - R_c` and
        :math:`\alpha_1 \rightarrow - \alpha_2`.

        Parameters
        ----------
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x' (tangential plane).

        Returns
        -------
        out : :class:`numpy.ndarray`
            The ABCD matrix for the beam splitter in the given `direction`.

        Raises
        ------
        err1 : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.

        err2 : :class:`.TotalReflectionError`
            If total reflection occurs at the beamsplitter - i.e. if :math:`\sin{\alpha_2} > 1.0`.
        """
        return super().ABCD(from_node, to_node, direction, symbolic)

    def _get_workspace(self, sim):
        _, is_changing = self._eval_parameters()

        refill = (
            (sim.is_audio and sim.model.fsig.f.is_changing)
            or self._model._trace_changed
            or self._angle_changed
            or sim.any_frequencies_changing
            or (len(is_changing) and is_changing.issubset(self.__changing_check))
        )

        ws = BeamsplitterWorkspace(self, sim, refill)
        # This assumes that nr1/nr2 cannot change during a simulation
        ws.nr1 = refractive_index(self.p1) or refractive_index(self.p2) or 1
        ws.nr2 = refractive_index(self.p3) or refractive_index(self.p4) or 1

        ws.Is = np.ones((sim.nhoms, 1))
        ws.set_fill_fn(beamsplitter_fill)
        self._allocate_knm_matrices(ws)

        # Initialise the ABCD matrix memory-views
        if sim.is_modal:
            try:
                ws.abcd_p1p2_x = self.ABCD(self.p1.i, self.p2.o, "x")
                ws.abcd_p1p2_y = self.ABCD(self.p1.i, self.p2.o, "y")
            except TotalReflectionError:
                ws.abcd_p1p2_x = None
                ws.abcd_p1p2_y = None
            try:
                ws.abcd_p2p1_x = self.ABCD(self.p2.i, self.p1.o, "x")
                ws.abcd_p2p1_y = self.ABCD(self.p2.i, self.p1.o, "y")
            except TotalReflectionError:
                ws.abcd_p2p1_x = None
                ws.abcd_p2p1_y = None
            try:
                ws.abcd_p3p4_x = self.ABCD(self.p3.i, self.p4.o, "x")
                ws.abcd_p3p4_y = self.ABCD(self.p3.i, self.p4.o, "y")
            except TotalReflectionError:
                ws.abcd_p3p4_x = None
                ws.abcd_p3p4_y = None
            try:
                ws.abcd_p4p3_x = self.ABCD(self.p4.i, self.p3.o, "x")
                ws.abcd_p4p3_y = self.ABCD(self.p4.i, self.p3.o, "y")
            except TotalReflectionError:
                ws.abcd_p4p3_x = None
                ws.abcd_p4p3_y = None

            ws.abcd_p1p3_x = self.ABCD(self.p1.i, self.p3.o, "x")
            ws.abcd_p1p3_y = self.ABCD(self.p1.i, self.p3.o, "y")
            ws.abcd_p3p1_x = self.ABCD(self.p3.i, self.p1.o, "x")
            ws.abcd_p3p1_y = self.ABCD(self.p3.i, self.p1.o, "y")
            ws.abcd_p2p4_x = self.ABCD(self.p2.i, self.p4.o, "x")
            ws.abcd_p2p4_y = self.ABCD(self.p2.i, self.p4.o, "y")
            ws.abcd_p4p2_x = self.ABCD(self.p4.i, self.p2.o, "x")
            ws.abcd_p4p2_y = self.ABCD(self.p4.i, self.p2.o, "y")

        return ws

    # def _fill_matrix(self, sim):
    #     values, is_changing = self._eval_parameters()

    #     if (
    #         sim.is_audio
    #         or self._model._trace_changed
    #         or self._angle_changed
    #         or sim.any_frequencies_changing
    #         or (len(is_changing) and is_changing.issubset(self.__changing_check))
    #     ):
    #         beamsplitter_fill(
    #             self, sim, values, self._cos_alpha, self._cos_alpha_2, sim.model.lambda0
    #         )

    def _fill_qnoise_rhs(self, sim):
        ws = sim.ws[self]
        if sim.is_modal:
            for freq in sim.frequencies:
                for k in range(sim.nhoms):
                    L1 = self.R * ws.K21_loss[k] + self.T * ws.K31_loss[k]
                    L2 = self.R * ws.K12_loss[k] + self.T * ws.K42_loss[k]
                    L3 = self.R * ws.K43_loss[k] + self.T * ws.K13_loss[k]
                    L4 = self.R * ws.K34_loss[k] + self.T * ws.K24_loss[k]
                    # TODO, can't access matrix like this!
                    sim.Mq[sim.field(self.p1.o, freq.index, k)] = (L1 + self.L) / 2
                    sim.Mq[sim.field(self.p2.o, freq.index, k)] = (L2 + self.L) / 2
                    sim.Mq[sim.field(self.p3.o, freq.index, k)] = (L3 + self.L) / 2
                    sim.Mq[sim.field(self.p4.o, freq.index, k)] = (L4 + self.L) / 2
        else:
            for freq in sim.frequencies:
                # TODO, can't access matrix like this!
                sim.Mq[sim.field(self.p1.o, freq.index, 0)] = self.L / 2
                sim.Mq[sim.field(self.p2.o, freq.index, 0)] = self.L / 2

    def _allocate_knm_matrices(self, ws):
        ws.knm_matrices = {}
        ws.knm_losses = {}
        ws.Is = np.eye(ws.sim.nhoms, dtype=np.complex128)
        losses = np.ones(ws.sim.nhoms)

        couplings = ["12", "21", "34", "43", "13", "31", "24", "42"]
        for c in couplings:
            matrices = ws.knm_matrices
            matrices[f"K{c}"] = KnmMatrix(ws.Is.copy(), self._model, self, kdir=c)
            matrices[f"K{c}_bh"] = KnmMatrix(ws.Is.copy(), self._model, self, kdir=c)
            matrices[f"K{c}_map"] = KnmMatrix(ws.Is.copy(), self._model, self, kdir=c)

            ws.knm_losses[f"K{c}_loss"] = losses.copy()

            setattr(ws, f"K{c}", ws.knm_matrices[f"K{c}"])
            setattr(ws, f"K{c}_loss", ws.knm_losses[f"K{c}_loss"])

    def _compute_knm_matrix_bayer_helms(
        self, sim, qx1, qy1, qx2, qy2, nr1, nr2, direction, Knm
    ):
        # port p1 -> p2 (reflection)
        if direction == KnmBSNodeDirection.BS12:
            xgamma = 2.0 * self.xbeta
            ygamma = 2.0 * self._cos_alpha * self.ybeta
            nr = nr1
        # port p2 -> p1 (reflection)
        elif direction == KnmBSNodeDirection.BS21:
            xgamma = 2.0 * self.xbeta
            ygamma = 2.0 * self._cos_alpha * self.ybeta
            nr = nr1
        # port p3 -> p4 (reflection)
        elif direction == KnmBSNodeDirection.BS34:
            xgamma = 2.0 * self.xbeta
            ygamma = -2.0 * self._cos_alpha_2 * self.ybeta
            nr = nr2
        # port p4 -> p3 (reflection)
        elif direction == KnmBSNodeDirection.BS43:
            xgamma = 2.0 * self.xbeta
            ygamma = -2.0 * self._cos_alpha_2 * self.ybeta
            nr = nr2
        # port p1 -> p3 (transmission)
        elif direction == KnmBSNodeDirection.BS13:
            GAMMA_FACTOR = -(1 - nr1 / nr2)
            xgamma = GAMMA_FACTOR * self.xbeta
            ygamma = GAMMA_FACTOR * self.ybeta
            nr = nr2
        # port p3 -> p1 (transmission)
        elif direction == KnmBSNodeDirection.BS31:
            GAMMA_FACTOR = 1 - nr2 / nr1
            xgamma = -GAMMA_FACTOR * self.xbeta
            ygamma = GAMMA_FACTOR * self.ybeta
            nr = nr1
        # port p2 -> p4 (transmission)
        elif direction == KnmBSNodeDirection.BS24:
            GAMMA_FACTOR = -(1 - nr1 / nr2)
            xgamma = GAMMA_FACTOR * self.xbeta
            ygamma = GAMMA_FACTOR * self.ybeta
            nr = nr2
        # port p4 -> p2 (transmission)
        elif direction == KnmBSNodeDirection.BS42:
            GAMMA_FACTOR = 1 - nr2 / nr1
            xgamma = -GAMMA_FACTOR * self.xbeta
            ygamma = GAMMA_FACTOR * self.ybeta
            nr = nr1

        compute_knm_matrix_bh(
            qx1,
            qy1,
            qx2,
            qy2,
            xgamma,
            ygamma,
            nr,
            sim.homs_view,
            sim.model.lambda0,
            reverse_gouy=False,
            out=Knm,
        )

    def _apply_knm_sequence(
        self, sim, qx1, qy1, qx2, qy2, nr1, nr2, direction, total_refl=False
    ):
        ws = sim.ws[self]

        if direction == KnmBSNodeDirection.BS12:
            Knm = ws.knm_matrices["K12"].data
            Knm_loss = ws.knm_losses["K12_loss"]
            Knm_bh = ws.knm_matrices["K12_bh"].data
            Knm_map = ws.knm_matrices["K12_map"].data
            turn = True
        elif direction == KnmBSNodeDirection.BS21:
            Knm = ws.knm_matrices["K21"].data
            Knm_loss = ws.knm_losses["K21_loss"]
            Knm_bh = ws.knm_matrices["K21_bh"].data
            Knm_map = ws.knm_matrices["K21_map"].data
            turn = True
        elif direction == KnmBSNodeDirection.BS34:
            Knm = ws.knm_matrices["K34"].data
            Knm_loss = ws.knm_losses["K34_loss"]
            Knm_bh = ws.knm_matrices["K34_bh"].data
            Knm_map = ws.knm_matrices["K34_map"].data
            turn = True
        elif direction == KnmBSNodeDirection.BS43:
            Knm = ws.knm_matrices["K43"].data
            Knm_loss = ws.knm_losses["K43_loss"]
            Knm_bh = ws.knm_matrices["K43_bh"].data
            Knm_map = ws.knm_matrices["K43_map"].data
            turn = True
        elif direction == KnmBSNodeDirection.BS13:
            Knm = ws.knm_matrices["K13"].data
            Knm_loss = ws.knm_losses["K13_loss"]
            Knm_bh = ws.knm_matrices["K13_bh"].data
            Knm_map = ws.knm_matrices["K13_map"].data
            turn = False
        elif direction == KnmBSNodeDirection.BS31:
            Knm = ws.knm_matrices["K31"].data
            Knm_loss = ws.knm_losses["K31_loss"]
            Knm_bh = ws.knm_matrices["K31_bh"].data
            Knm_map = ws.knm_matrices["K31_map"].data
            turn = False
        elif direction == KnmBSNodeDirection.BS24:
            Knm = ws.knm_matrices["K24"].data
            Knm_loss = ws.knm_losses["K24_loss"]
            Knm_bh = ws.knm_matrices["K24_bh"].data
            Knm_map = ws.knm_matrices["K24_map"].data
            turn = False
        elif direction == KnmBSNodeDirection.BS42:
            Knm = ws.knm_matrices["K42"].data
            Knm_loss = ws.knm_losses["K42_loss"]
            Knm_bh = ws.knm_matrices["K42_bh"].data
            Knm_map = ws.knm_matrices["K42_map"].data
            turn = False

        # total internal reflection at beam splitter so set couplings to zero
        if total_refl:
            Knm *= 0
            Knm_bh *= 0
            Knm_map *= 0

        else:
            # TODO (sjr) map coupling coefficient calculations

            # compute coupling coefficients via Bayer-Helms
            self._compute_knm_matrix_bayer_helms(
                sim, qx1, qy1, qx2, qy2, nr1, nr2, direction, Knm_bh
            )

            # compute combined Knm matrix
            Knm_no_rgouy = Knm_bh @ Knm_map

            # apply the reverse gouy phase
            rev_all_gouy(Knm_no_rgouy, sim.homs_view, qx1, qy1, qx2, qy2, out=Knm)
            # zero the phase of TEM00 -> TEM00 coefficient
            if sim.model.phase_config.ZERO_K00:
                zero_tem00_phase(Knm, out=Knm)

            if turn:
                flip_odd_horizontal(Knm, sim.homs_view, out=Knm)

        # compute total losses from each (n,m) to all
        # couplings (for quantum noise calcs)
        knm_loss(Knm, out=Knm_loss)

    def _compute_knm_matrices(self, sim, force=False):
        ws = sim.ws[self]

        if not force:
            if not self._model._trace_changed and not self._angle_changed:
                LOGGER.info(
                    "No knm dependent parameters have changed, skipping recomputation "
                    f"of knm matrices for: {self.name}"
                )
                return

        LOGGER.info(f"Computing knm matrices for: {self.name}")

        # get beam parameters...
        node_q_map = sim.model.last_trace
        qx_p1i, qy_p1i, _ = node_q_map[self.p1.i]
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]
        qx_p2o, qy_p2o, _ = node_q_map[self.p2.o]
        qx_p3i, qy_p3i, _ = node_q_map[self.p3.i]
        qx_p3o, qy_p3o, _ = node_q_map[self.p3.o]
        qx_p4i, qy_p4i, _ = node_q_map[self.p4.i]
        qx_p4o, qy_p4o, _ = node_q_map[self.p4.o]

        # ... and refractive indices of spaces
        nr1 = refractive_index(self.p1) or refractive_index(self.p2) or 1
        nr2 = refractive_index(self.p3) or refractive_index(self.p4) or 1

        total_reflections = {
            KnmBSNodeDirection.BS12: False,
            KnmBSNodeDirection.BS21: False,
            KnmBSNodeDirection.BS34: False,
            KnmBSNodeDirection.BS43: False,
        }

        # compute propagations of q -> q' for each coupling
        # to be used as the input bases for computing knm
        # -> reflections
        try:
            qx_p1i_prefl = transform_q(
                self.ABCD(self.p1.i, self.p2.o, "x"), qx_p1i.q, nr1, nr1
            )
            qy_p1i_prefl = transform_q(
                self.ABCD(self.p1.i, self.p2.o, "y"), qy_p1i.q, nr1, nr1
            )
        except TotalReflectionError:
            total_reflections[KnmBSNodeDirection.BS12] = True
            qx_p1i_prefl = None
            qy_p1i_prefl = None

        try:
            qx_p2i_prefl = transform_q(
                self.ABCD(self.p2.i, self.p1.o, "x"), qx_p2i.q, nr1, nr1
            )
            qy_p2i_prefl = transform_q(
                self.ABCD(self.p2.i, self.p1.o, "y"), qy_p2i.q, nr1, nr1
            )
        except TotalReflectionError:
            total_reflections[KnmBSNodeDirection.BS21] = True
            qx_p2i_prefl = None
            qy_p2i_prefl = None

        try:
            qx_p3i_prefl = transform_q(
                self.ABCD(self.p3.i, self.p4.o, "x"), qx_p3i.q, nr2, nr2
            )
            qy_p3i_prefl = transform_q(
                self.ABCD(self.p3.i, self.p4.o, "y"), qy_p3i.q, nr2, nr2
            )
        except TotalReflectionError:
            total_reflections[KnmBSNodeDirection.BS34] = True
            qx_p3i_prefl = None
            qy_p3i_prefl = None

        try:
            qx_p4i_prefl = transform_q(
                self.ABCD(self.p4.i, self.p3.o, "x"), qx_p4i.q, nr2, nr2
            )
            qy_p4i_prefl = transform_q(
                self.ABCD(self.p4.i, self.p3.o, "y"), qy_p4i.q, nr2, nr2
            )
        except TotalReflectionError:
            total_reflections[KnmBSNodeDirection.BS43] = True
            qx_p4i_prefl = None
            qy_p4i_prefl = None

        # -> transmissions
        qx_p1i_ptrns = transform_q(
            self.ABCD(self.p1.i, self.p3.o, "x"), qx_p1i.q, nr1, nr2
        )
        qy_p1i_ptrns = transform_q(
            self.ABCD(self.p1.i, self.p3.o, "y"), qy_p1i.q, nr1, nr2
        )
        qx_p2i_ptrns = transform_q(
            self.ABCD(self.p2.i, self.p4.o, "x"), qx_p2i.q, nr1, nr2
        )
        qy_p2i_ptrns = transform_q(
            self.ABCD(self.p2.i, self.p4.o, "y"), qy_p2i.q, nr1, nr2
        )
        qx_p3i_ptrns = transform_q(
            self.ABCD(self.p3.i, self.p1.o, "x"), qx_p3i.q, nr2, nr1
        )
        qy_p3i_ptrns = transform_q(
            self.ABCD(self.p3.i, self.p1.o, "y"), qy_p3i.q, nr2, nr1
        )
        qx_p4i_ptrns = transform_q(
            self.ABCD(self.p4.i, self.p2.o, "x"), qx_p4i.q, nr2, nr1
        )
        qy_p4i_ptrns = transform_q(
            self.ABCD(self.p4.i, self.p2.o, "y"), qy_p4i.q, nr2, nr1
        )

        # K12 calculations
        self._apply_knm_sequence(
            sim,
            qx_p1i_prefl,
            qy_p1i_prefl,
            qx_p2o.q,
            qy_p2o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS12,
            total_reflections[KnmBSNodeDirection.BS12],
        )

        # K21 calculations
        self._apply_knm_sequence(
            sim,
            qx_p2i_prefl,
            qy_p2i_prefl,
            qx_p1o.q,
            qy_p1o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS21,
            total_reflections[KnmBSNodeDirection.BS21],
        )

        # K34 calculations
        self._apply_knm_sequence(
            sim,
            qx_p3i_prefl,
            qy_p3i_prefl,
            qx_p4o.q,
            qy_p4o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS34,
            total_reflections[KnmBSNodeDirection.BS34],
        )

        # K43 calculations
        self._apply_knm_sequence(
            sim,
            qx_p4i_prefl,
            qy_p4i_prefl,
            qx_p3o.q,
            qy_p3o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS43,
            total_reflections[KnmBSNodeDirection.BS43],
        )

        # K13 calculations
        self._apply_knm_sequence(
            sim,
            qx_p1i_ptrns,
            qy_p1i_ptrns,
            qx_p3o.q,
            qy_p3o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS13,
        )

        # K31 calculations
        self._apply_knm_sequence(
            sim,
            qx_p3i_ptrns,
            qy_p3i_ptrns,
            qx_p1o.q,
            qy_p1o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS31,
        )

        # K24 calculations
        self._apply_knm_sequence(
            sim,
            qx_p2i_ptrns,
            qy_p2i_ptrns,
            qx_p4o.q,
            qy_p4o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS24,
        )

        # K42 calculations
        self._apply_knm_sequence(
            sim,
            qx_p4i_ptrns,
            qy_p4i_ptrns,
            qx_p2o.q,
            qy_p2o.q,
            nr1,
            nr2,
            KnmBSNodeDirection.BS42,
        )

        if "K12" in self.knm_logging:
            LOGGER.info("\n%s", ws.K12)
        if "K21" in self.knm_logging:
            LOGGER.info("\n%s", ws.K21)
        if "K34" in self.knm_logging:
            LOGGER.info("\n%s", ws.K34)
        if "K43" in self.knm_logging:
            LOGGER.info("\n%s", ws.K43)
        if "K13" in self.knm_logging:
            LOGGER.info("\n%s", ws.K13)
        if "K31" in self.knm_logging:
            LOGGER.info("\n%s", ws.K31)
        if "K24" in self.knm_logging:
            LOGGER.info("\n%s", ws.K24)
        if "K42" in self.knm_logging:
            LOGGER.info("\n%s", ws.K42)
