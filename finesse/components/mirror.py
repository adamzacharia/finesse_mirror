"""
Dielectric interface type components representing physical mirrors.
"""

import enum
import logging

import numpy as np

from finesse.element import model_parameter, Rebuild
from finesse.knm import (
    KnmMatrix,
    compute_knm_matrix_bh,
    rev_all_gouy,
    zero_tem00_phase,
    flip_odd_horizontal,
    knm_loss,
)
from finesse.utilities import refractive_index
from finesse.utilities.maths import transform_q

from finesse.components.modal.mirror import (
    mirror_fill,
    MirrorWorkspace,
    MirrorConnections,
)
from finesse.components.general import Surface, InteractionType
from finesse.components.node import NodeDirection, NodeType

LOGGER = logging.getLogger(__name__)


@enum.unique
class KnmMirrorNodeDirection(enum.IntEnum):
    MR11 = 1
    MR12 = 2
    MR21 = 3
    MR22 = 4


# FIXME (sjr) these have to be repeated currently as the descriptors
#             are not inherited from Surface
@model_parameter("R", 0.5, Rebuild.PlaneWave, validate="_check_R", setter="set_RTL")
@model_parameter("T", 0.5, Rebuild.PlaneWave, validate="_check_T", setter="set_RTL")
@model_parameter("L", 0.0, Rebuild.PlaneWave, validate="_check_L", setter="set_RTL")
@model_parameter("phi", 0, Rebuild.PlaneWave, units="degrees", validate="_check_phi")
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

    mass : :class:`.parameter`, optional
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
        self.mech._add_node("z")
        self.mech._add_node("yaw")
        self.mech._add_node("pitch")

        # Modulation inputs couple to the mirror's mechanical motion
        self._add_port("phase_sig", NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling("SIGPHS_Z", self.phase_sig.i, self.mech.z)

        # Optic to motion couplings
        self._register_node_coupling("P1i_Z", self.p1.i, self.mech.z)
        self._register_node_coupling("P2i_Z", self.p2.i, self.mech.z)
        self._register_node_coupling("P1o_Z", self.p1.o, self.mech.z)
        self._register_node_coupling("P2o_Z", self.p2.o, self.mech.z)
        # motion to optic coupling: phase coupling on reflection
        self._register_node_coupling("Z_P1o", self.mech.z, self.p1.o)
        self._register_node_coupling("Z_P2o", self.mech.z, self.p2.o)

        self.__changing_check = set((self.R, self.T, self.phi))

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

        self._abcd_matrices[(from_node, to_node, direction)] = M_sym, M_num

    def ABCD(self, from_node, to_node, direction="x", symbolic=False):
        r"""Computes and returns the ABCD matrix of the mirror for
        the specified coupling.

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

        Parameters
        ----------
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x'.

        Returns
        -------
        out : :class:`numpy.ndarray`
            The ABCD matrix for the mirror.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.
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

        ws = MirrorWorkspace(self, sim, refill)
        ws.Is = np.ones((sim.nhoms, 1))
        ws.set_fill_fn(mirror_fill)
        # TODO (sjr) Scattering matrix allocation will probably be changed soon
        self._allocate_knm_matrices(sim, ws)

        # Initialise the ABCD matrix memory-views
        if sim.is_modal:
            ws.abcd_p1p1_x = self.ABCD(self.p1.i, self.p1.o, "x")
            ws.abcd_p1p1_y = self.ABCD(self.p1.i, self.p1.o, "y")
            ws.abcd_p2p2_x = self.ABCD(self.p2.i, self.p2.o, "x")
            ws.abcd_p2p2_y = self.ABCD(self.p2.i, self.p2.o, "y")

            ws.abcd_p1p2_x = self.ABCD(self.p1.i, self.p2.o, "x")
            ws.abcd_p1p2_y = self.ABCD(self.p1.i, self.p2.o, "y")
            ws.abcd_p2p1_x = self.ABCD(self.p2.i, self.p1.o, "x")
            ws.abcd_p2p1_y = self.ABCD(self.p2.i, self.p1.o, "y")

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

    def _allocate_knm_matrices(self, sim, ws: MirrorWorkspace):
        ws.Is = np.eye(sim.nhoms, dtype=np.complex128)
        losses = np.ones(sim.nhoms)
        ws.knm_matrices = {}
        ws.knm_losses = {}
        ws._prev_bh = {}
        ws._prev_bh[KnmMirrorNodeDirection.MR11] = ()
        ws._prev_bh[KnmMirrorNodeDirection.MR12] = ()
        ws._prev_bh[KnmMirrorNodeDirection.MR21] = ()
        ws._prev_bh[KnmMirrorNodeDirection.MR22] = ()

        couplings = ["11", "12", "21", "22"]

        for c in couplings:
            matrices = ws.knm_matrices
            matrices[f"K{c}"] = KnmMatrix(ws.Is.copy(), self._model, self, kdir=c)
            matrices[f"K{c}_bh"] = KnmMatrix(ws.Is.copy(), self._model, self, kdir=c)
            matrices[f"K{c}_map"] = KnmMatrix(ws.Is.copy(), self._model, self, kdir=c)
            matrices[f"K{c}_aperture"] = KnmMatrix(
                ws.Is.copy(), self._model, self, kdir=c
            )

            ws.knm_losses[f"K{c}_loss"] = losses.copy()

            setattr(ws, f"K{c}", ws.knm_matrices[f"K{c}"])
            setattr(ws, f"K{c}_loss", ws.knm_losses[f"K{c}_loss"])

    def _compute_knm_matrix_bayer_helms(
        self, sim, qx1, qy1, qx2, qy2, nr1, nr2, direction, Knm
    ):
        ws = sim.ws[self]
        state = (qx1, qy1, qx2, qy2, nr1, nr2, self.xbeta.value, self.ybeta.value)

        if state == ws._prev_bh[direction]:
            return
        else:
            ws._prev_bh[direction] = state

        # port p1 -> p1 (reflection)
        if direction == KnmMirrorNodeDirection.MR11:
            xgamma = 2.0 * self.xbeta
            ygamma = 2.0 * self.ybeta
            nr = nr1
        # port p2 -> p2 (reflection)
        elif direction == KnmMirrorNodeDirection.MR22:
            xgamma = 2.0 * self.xbeta
            ygamma = -2.0 * self.ybeta
            nr = nr2
        # port p1 -> p2 (transmission)
        elif direction == KnmMirrorNodeDirection.MR12:
            GAMMA_FACTOR = -(1 - nr1 / nr2)
            xgamma = GAMMA_FACTOR * self.xbeta
            ygamma = GAMMA_FACTOR * self.ybeta
            nr = nr2
        # port p2 -> p1 (transmission)
        elif direction == KnmMirrorNodeDirection.MR21:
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

    def _apply_knm_sequence(self, ws, qx1, qy1, qx2, qy2, nr1, nr2, direction):
        """Compute the coupling coefficient matrices in the correct order."""
        sim = ws.sim

        # Get the correct knm matrices
        if direction == KnmMirrorNodeDirection.MR11:
            Knm = ws.knm_matrices["K11"].data
            Knm_loss = ws.knm_losses["K11_loss"]
            Knm_bh = ws.knm_matrices["K11_bh"].data
            # Knm_map = ws.knm_matrices["K11_map"].data
            # Knm_aperture = ws.knm_matrices["K11_aperture"].data
            turn = True
        elif direction == KnmMirrorNodeDirection.MR22:
            Knm = ws.knm_matrices["K22"].data
            Knm_loss = ws.knm_losses["K22_loss"]
            Knm_bh = ws.knm_matrices["K22_bh"].data
            # Knm_map = ws.knm_matrices["K22_map"].data
            # Knm_aperture = ws.knm_matrices["K22_aperture"].data
            turn = True
        elif direction == KnmMirrorNodeDirection.MR12:
            Knm = ws.knm_matrices["K12"].data
            Knm_loss = ws.knm_losses["K12_loss"]
            Knm_bh = ws.knm_matrices["K12_bh"].data
            # Knm_map = ws.knm_matrices["K12_map"].data
            # Knm_aperture = ws.knm_matrices["K12_aperture"].data
            turn = False
        elif direction == KnmMirrorNodeDirection.MR21:
            Knm = ws.knm_matrices["K21"].data
            Knm_loss = ws.knm_losses["K21_loss"]
            Knm_bh = ws.knm_matrices["K21_bh"].data
            # Knm_map = ws.knm_matrices["K21_map"].data
            # Knm_aperture = ws.knm_matrices["K21_aperture"].data
            turn = False

        # TODO (sjr) map coupling coefficient calculations
        # compute coupling coefficients via Bayer-Helms
        self._compute_knm_matrix_bayer_helms(
            ws.sim, qx1, qy1, qx2, qy2, nr1, nr2, direction, Knm_bh
        )

        # TODO (sjr) aperture calculations

        # compute combined Knm matrix
        # Knm_no_rgouy = Knm_aperture @ Knm_bh @ Knm_map
        Knm_no_rgouy = Knm_bh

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

    def _compute_knm_matrices(self, ws, force=False):
        sim = ws.sim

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
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p1i, qy_p1i, _ = node_q_map[self.p1.i]
        qx_p2o, qy_p2o, _ = node_q_map[self.p2.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]

        # ... and refractive indices of spaces attached to mirror
        nr1 = refractive_index(self.p1) or 1
        nr2 = refractive_index(self.p2) or 1

        # compute propagations of q -> q' for each coupling
        # to be used as the input bases for computing knm
        qx_p1i_prefl = transform_q(
            self.ABCD(self.p1.i, self.p1.o, "x"), qx_p1i.q, nr1, nr1
        )
        qy_p1i_prefl = transform_q(
            self.ABCD(self.p1.i, self.p1.o, "y"), qy_p1i.q, nr1, nr1
        )
        qx_p2i_prefl = transform_q(
            self.ABCD(self.p2.i, self.p2.o, "x"), qx_p2i.q, nr2, nr2
        )
        qy_p2i_prefl = transform_q(
            self.ABCD(self.p2.i, self.p2.o, "y"), qy_p2i.q, nr2, nr2
        )
        qx_p1i_ptrns = transform_q(
            self.ABCD(self.p1.i, self.p2.o, "x"), qx_p1i.q, nr1, nr2
        )
        qy_p1i_ptrns = transform_q(
            self.ABCD(self.p1.i, self.p2.o, "y"), qy_p1i.q, nr1, nr2
        )
        qx_p2i_ptrns = transform_q(
            self.ABCD(self.p2.i, self.p1.o, "x"), qx_p2i.q, nr2, nr1
        )
        qy_p2i_ptrns = transform_q(
            self.ABCD(self.p2.i, self.p1.o, "y"), qy_p2i.q, nr2, nr1
        )

        # K11 calculations
        self._apply_knm_sequence(
            sim,
            qx_p1i_prefl,
            qy_p1i_prefl,
            qx_p1o.q,
            qy_p1o.q,
            nr1,
            nr2,
            KnmMirrorNodeDirection.MR11,
        )

        # K22 calculations
        self._apply_knm_sequence(
            sim,
            qx_p2i_prefl,
            qy_p2i_prefl,
            qx_p2o.q,
            qy_p2o.q,
            nr1,
            nr2,
            KnmMirrorNodeDirection.MR22,
        )

        # K12 calculations
        self._apply_knm_sequence(
            sim,
            qx_p1i_ptrns,
            qy_p1i_ptrns,
            qx_p2o.q,
            qy_p2o.q,
            nr1,
            nr2,
            KnmMirrorNodeDirection.MR12,
        )

        # K21 calculations
        self._apply_knm_sequence(
            sim,
            qx_p2i_ptrns,
            qy_p2i_ptrns,
            qx_p1o.q,
            qy_p1o.q,
            nr1,
            nr2,
            KnmMirrorNodeDirection.MR21,
        )

        if "K11" in self.knm_logging:
            LOGGER.info("\n%s", self.K11)
        if "K12" in self.knm_logging:
            LOGGER.info("\n%s", self.K12)
        if "K21" in self.knm_logging:
            LOGGER.info("\n%s", self.K21)
        if "K22" in self.knm_logging:
            LOGGER.info("\n%s", self.K22)
