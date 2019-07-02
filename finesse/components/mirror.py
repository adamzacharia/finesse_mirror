"""
Dielectric interface type components representing physical mirrors.
"""

import enum

import numpy as np

from finesse import constants
from finesse.element import model_parameter, Rebuild
from finesse.knm import run_bayer_helms
from finesse.utilities import refractive_indices
from finesse.utilities.maths import apply_ABCD as apply

from finesse.components.general import Surface, InteractionType
from finesse.components.node import NodeDirection, NodeType

class KnmMirrorNodeDirection(enum.IntEnum):
    MR11 = 1
    MR12 = 2
    MR21 = 3
    MR22 = 4

# TODO (sjr) these have to be repeated currently as the descriptors
#            are not inherited from Surface
@model_parameter('R', 0.99, Rebuild.PlaneWave, "_check_R")
@model_parameter('T', 0.01, Rebuild.PlaneWave, "_check_T")
@model_parameter('L', 0.0, Rebuild.PlaneWave, "_check_L")
@model_parameter('phi', 0, Rebuild.PlaneWave, "_check_phi")
@model_parameter('Rcx', np.inf, Rebuild.HOM)
@model_parameter('Rcy', np.inf, Rebuild.HOM)
@model_parameter('xbeta', 0.0, Rebuild.HOM)
@model_parameter('ybeta', 0.0, Rebuild.HOM)
class Mirror(Surface):
    """
    A class representing a mirror optical component with associated
    properties such as reflectivity, tuning and radius of curvature.
    """
    def __init__(self,
        name,
        R=None, T=None, L=None,
        phi=0.0,
        Rc=np.inf,
        xbeta=0.0, ybeta=0.0
    ):
        """
        Constructs a new `Mirror` instance with the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Mirror` instance.

        R : float, optional
            Reflectivity of the mirror, default is 0.5.

        T : float, optional
            Transmittance of the mirror, default is 0.5.

        L : float, optional
            Loss of the mirror, default is 0.0.

        phi : float, optional
            Tuning of the mirror [in degrees], default is 0.0.

        Rc : float or container of two floats, optional
            The radius of curvature of the mirror (in metres), default
            is a flat mirror (`Rc=np.inf`). Astigmatic mirrors can also
            be set with `Rc=(Rcx, Rcy)`.
        """
        super().__init__(name, R, T, L, phi, Rc, xbeta, ybeta)

        self._add_port('p1', NodeType.OPTICAL)
        self.p1._add_node("i",  NodeDirection.INPUT)
        self.p1._add_node("o",  NodeDirection.OUTPUT)

        self._add_port('p2', NodeType.OPTICAL)
        self.p2._add_node("i",  NodeDirection.INPUT)
        self.p2._add_node("o",  NodeDirection.OUTPUT)

        # Optic to optic couplings
        self._register_node_coupling(self.p1.i, self.p1.o, interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.p2.i, self.p2.o, interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.p1.i, self.p2.o, interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p2.i, self.p1.o, interaction_type=InteractionType.TRANSMISSION)

        # Mirror motion couplings
        self._add_port('mech', NodeType.MECHANICAL)
        self.mech._add_node("z")
        self.mech._add_node("yaw")
        self.mech._add_node("pitch")

        # Modulation inputs couple to the mirror's mechanical motion
        self._add_port('phase_sig', NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling(self.phase_sig.i, self.mech.z)

        # Optic to motion couplings
        # self._register_node_coupling(self.p1.i, self.mech.z)
        # self._register_node_coupling(self.p2.i, self.mech.z)
        # self._register_node_coupling(self.p1.o, self.mech.z)
        # self._register_node_coupling(self.p2.o, self.mech.z)
        # motion to optic coupling: phase coupling on reflection
        self._register_node_coupling(self.mech.z, self.p1.o)
        self._register_node_coupling(self.mech.z, self.p2.o)


    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of the mirror. For transmission
        this is given by,

        .. math::
            M_{t} = \begin{pmatrix}
                        1 & 0 \\
                        \frac{n_2 - n_1}{R_c} & 1
                    \end{pmatrix},

        where :math:`n_2` and :math:`n_1` are the indices of refraction of the spaces
        connected to the mirror and :math:`R_c` is the radius of curvature of the mirror.

        For reflection this is given by,

        .. math::
            M_{r} = \begin{pmatrix}
                        1 & 0 \\
                        -\frac{2n_1}{R_c} & 1
                    \end{pmatrix}.

        The sign of the radius is defined such that :math:`R_c` is negative if the centre of
        the sphere is located in the direction of propagation.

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
        out : :class:`numpy.matrix`
            The ABCD matrix for the mirror.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        if not self._recompute_abcd:
            stored_M = self._abcd_matrices.get((from_node, to_node, direction), None)
            if stored_M is not None:
                return stored_M

        self._ABCD_prechecks(from_node, to_node)

        if direction == 'x':
            Rc = self.Rcx
        else:
            Rc = self.Rcy

        if self.interaction_type(from_node, to_node) == InteractionType.REFLECTION:
            fn_space = from_node.space
            nr = 1.0 if fn_space is None else fn_space.nr
            M = np.matrix(
                [
                    [1.0, 0.0],
                    [-2*nr/Rc if from_node.port is self.p1 else 2*nr/Rc, 1.0]
                ]
            )
            self._store_ABCD(M, from_node, to_node, direction)
            return M

        # transmission
        fn_space = from_node.space
        tn_space = to_node.space

        nr1 = 1.0 if fn_space is None else fn_space.nr
        nr2 = 1.0 if tn_space is None else tn_space.nr

        M = np.matrix(
            [
                [1.0, 0.0],
                [(nr2-nr1)/Rc if from_node.port is self.p1 else -(nr2-nr1)/Rc, 1.0]
            ]
        )
        self._store_ABCD(M, from_node, to_node, direction)
        return M

    def _on_build(self, sim):
        nhom = sim.homs.shape[0]
        self.__I = np.eye(nhom, dtype=np.complex128)
        # TODO (sjr) K11, K12, K21, K22 initialisations should only happen once
        self.K11 = np.eye(nhom, dtype=np.complex128)
        self.K12 = np.eye(nhom, dtype=np.complex128)
        self.K21 = np.eye(nhom, dtype=np.complex128)
        self.K22 = np.eye(nhom, dtype=np.complex128)

        # compute K11, K22, K12, K21
        self._make_knm_matrices(sim)
        self.K11_loss = np.ones(nhom, dtype=np.float64)
        self.K12_loss = np.ones(nhom, dtype=np.float64)
        self.K21_loss = np.ones(nhom, dtype=np.float64)
        self.K22_loss = np.ones(nhom, dtype=np.float64)

        for n in range(nhom):
            self.K11_loss[n] -= np.sum(np.abs(self.K11[n])**2)
            self.K12_loss[n] -= np.sum(np.abs(self.K12[n])**2)
            self.K21_loss[n] -= np.sum(np.abs(self.K21[n])**2)
            self.K22_loss[n] -= np.sum(np.abs(self.K22[n])**2)


    def _fill_matrix(self, sim, carrier=None):
        for freq in sim.frequencies:
            # Optical to optical connections
            np.multiply(self._r * self._tuning,  self.K11, out=sim[(self, 'p1.i->p1.o', freq, freq)][:])
            np.multiply(self._r * self._ctuning, self.K22, out=sim[(self, 'p2.i->p2.o', freq, freq)][:])
            np.multiply(self._it,                self.K12, out=sim[(self, 'p1.i->p2.o', freq, freq)][:])
            np.multiply(self._it,                self.K21, out=sim[(self, 'p2.i->p1.o', freq, freq)][:])

            if sim.is_audio:
                assert(carrier is not None)

                k = 2*np.pi/sim.model.lambda0 # wavenumber

                # -------------------------------------------------
                # Mechanical to optical connections
                # -------------------------------------------------
                # - Longitudinal
                # -------------------------------------------------
                # Need to modulate the reflected carrier field
                # TODO: not quite right yet for HOMs as we need to grab
                # the N_hom x 1 matrix to multiply by the scattering matrix
                c_p1_i = carrier.out[carrier.field(self.p1.i)]
                c_p2_i = carrier.out[carrier.field(self.p2.i)]

                fac = 1j * k * self._r # scaling factor for longitudinal motion

                # As we've already computed the scattering matrix on
                # reflection we should use that
                np.multiply(fac * c_p1_i,
                            sim[(self, 'p1.i->p1.o', freq, freq)][:],
                            out=sim[(self, 'mech.z->p1.o', None, freq)][:])

                # extra 180 phase here as we're doing the opposite
                # modulation when looked at from the other side of the mirror
                np.multiply(- fac * c_p2_i,
                            sim[(self, 'p2.i->p2.o', freq, freq)][:],
                            out=sim[(self, 'mech.z->p2.o', None, freq)][:])
                # -------------------------------------------------

                # -------------------------------------------------
                # Optical to mechanical connections
                # -------------------------------------------------
                # - Longitudinal
                # -------------------------------------------------
                # np.multiply(0, 0, out=sim[(self, 'p1.i->mech.z', freq, None)][:])
                # np.multiply(0, 0, out=sim[(self, 'p1.o->mech.z', freq, None)][:])
                # np.multiply(0, 0, out=sim[(self, 'p2.i->mech.z', freq, None)][:])
                # np.multiply(0, 0, out=sim[(self, 'p2.o->mech.z', freq, None)][:])
                # -------------------------------------------------


    def _fsig(self, sim, carrier_sim, phase, mod_type, amp=1):
        # TODO: for now, just assuming phase fsig on a fixed mirror, ignoring
        # mass, knm matrix etc.
        for freq in sim.frequencies.values():
            ph = 90 + freq.order * phase
            # TODO: Replace factor of 1 with epsilon (is this EPSILON0_C?)
            factor = amp * 1 * 0.5
            # TODO: Remove hardcoded f0 value
            f0 = constants.C_LIGHT / 1064e-9
            factor *= 2 * (1 + freq.carrier.f / f0) * self._r
            ph1 = self.phi * ((1 + freq.f / f0) + (1 + freq.carrier.f / f0))

            for i, hom in enumerate(sim.homs):
                tn = int(hom[0])
                turn = -1**tn
                idx = carrier_sim.field(self.p1.i, freq.carrier.index, i)
                car = carrier_sim.out[idx]
                sig = (turn * factor) * car * np.exp(1j * np.deg2rad(ph + ph1))
                if (freq.order < 0):
                    # Conjugate lower sideband
                    sig = sig.conj()
                sim.M().set_rhs(sim.field(self.p1.o, freq.index, i), sig)

            for i, hom in enumerate(sim.homs):
                tn = int(hom[0])
                turn = -1**tn
                idx = carrier_sim.field(self.p2.i, freq.carrier.index, i)
                car = carrier_sim.out[idx]
                sig = (turn * factor) * car * np.exp(1j * np.deg2rad(ph - ph1 + 180 * freq.order))
                if (freq.order < 0):
                    # Conjugate lower sideband
                    sig = sig.conj()
                sim.M().set_rhs(sim.field(self.p2.o, freq.index, i), sig)


    def _fill_qnoise_rhs(self, sim):
        if sim.is_modal:
            for freq in sim.frequencies:
                for k in range(sim.homs.shape[0]):
                    L1 = self.R * self.K11_loss[k] + self.T * self.K21_loss[k]
                    L2 = self.R * self.K22_loss[k] + self.T * self.K12_loss[k]
                    sim.Mq[sim.field(self.p1.o, freq.index, k)] = (L1 + self.L) / 2
                    sim.Mq[sim.field(self.p2.o, freq.index, k)] = (L2 + self.L) / 2
        else:
            for freq in sim.frequencies:
                sim.Mq[sim.field(self.p1.o, freq.index, 0)] = self.L / 2
                sim.Mq[sim.field(self.p2.o, freq.index, 0)] = self.L / 2

    def _make_singular_knm_matrix(
        self, sim,
        qx1, qy1, qx2, qy2,
        nr1, nr2,
        direction
    ):
        # node p1.i -> p1.o (reflection port p1 -> p1)
        if direction == KnmMirrorNodeDirection.MR11:
            xgamma = 2*self.xbeta
            ygamma = 2*self.ybeta
            run_bayer_helms(
                self.K11,
                qx1, qy1, qx2, qy2,
                xgamma, ygamma,
                nr1,
                sim.homs,
                sim.model.lambda0
            )
        # node p2.i -> p2.o (reflection port p2 -> p2)
        elif direction == KnmMirrorNodeDirection.MR22:
            xgamma =  2*self.xbeta
            ygamma = -2*self.ybeta
            run_bayer_helms(
                self.K22,
                qx1, qy1, qx2, qy2,
                xgamma, ygamma,
                nr2,
                sim.homs,
                sim.model.lambda0
            )
        # node p1.i -> p2.o (transmission port p1 -> p2)
        elif direction == KnmMirrorNodeDirection.MR12:
            GAMMA_FACTOR = -(1 - nr1/nr2)
            xgamma = GAMMA_FACTOR * self.xbeta
            ygamma = GAMMA_FACTOR * self.ybeta
            run_bayer_helms(
                self.K12,
                qx1, qy1, qx2, qy2,
                xgamma, ygamma,
                nr2,
                sim.homs,
                sim.model.lambda0
            )
        # node p2.i -> p1.o (transmission port p2 -> p1)
        elif direction == KnmMirrorNodeDirection.MR21:
            GAMMA_FACTOR = (1 - nr2/nr1)
            xgamma = -GAMMA_FACTOR * self.xbeta
            ygamma = GAMMA_FACTOR * self.ybeta
            run_bayer_helms(
                self.K21,
                qx1, qy1, qx2, qy2,
                xgamma, ygamma,
                nr1,
                sim.homs,
                sim.model.lambda0
            )

    def _make_knm_matrices(self, sim):
        # if no lengths, radii of curvature, focal lengths or refractive indices
        # have changed in the model since last pass, then don't recompute Knm matrices
        #if not self._model._retrace_required:
        #    return

        Nhoms = sim.model.Nhoms

        # plane-wave simulation, set knm matrices to identity
        if not sim.is_modal:
            #self.K11 = np.eye(Nhoms, dtype=np.complex128)
            #self.K12 = np.eye(Nhoms, dtype=np.complex128)
            #self.K21 = np.eye(Nhoms, dtype=np.complex128)
            #self.K22 = np.eye(Nhoms, dtype=np.complex128)
            return

        # get beam parameters...
        node_q_map = sim.model.last_trace.data
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p1i, qy_p1i, _ = node_q_map[self.p1.i]
        qx_p2o, qy_p2o, _ = node_q_map[self.p2.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]

        # ... and refractive indices of spaces attached to mirror
        nr1, nr2 = refractive_indices(self.p1, self.p2)

        if nr1 == 0:
            raise ValueError(f"refractive index nr1 zero in _make_knm_matrices of {self}")
        if nr2 == 0:
            raise ValueError(f"refractive index nr2 zero in _make_knm_matrices of {self}")

        # compute propagations of q -> q' for each coupling
        # to be used as the input bases for computing knm
        qx_p1i_prefl = apply(self.ABCD(self.p1.i, self.p1.o, 'x'), qx_p1i, nr1, nr1)
        qy_p1i_prefl = apply(self.ABCD(self.p1.i, self.p1.o, 'y'), qy_p1i, nr1, nr1)
        qx_p2i_prefl = apply(self.ABCD(self.p2.i, self.p2.o, 'x'), qx_p2i, nr2, nr2)
        qy_p2i_prefl = apply(self.ABCD(self.p2.i, self.p2.o, 'y'), qy_p2i, nr2, nr2)
        qx_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'x'), qx_p1i, nr1, nr2)
        qy_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'y'), qy_p1i, nr1, nr2)
        qx_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'x'), qx_p2i, nr2, nr1)
        qy_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'y'), qy_p2i, nr2, nr1)

        # NOTE checks for zero xbeta, ybeta and zero mismatches done in knm.pyx
        #      -> probably faster in the C code, even after a couple of function
        #         calls, than doing the checks directly here

        # K11
        self._make_singular_knm_matrix(
            sim, qx_p1i_prefl, qy_p1i_prefl, qx_p1o, qy_p1o,
            nr1, nr2,
            KnmMirrorNodeDirection.MR11
        )
        # K22
        self._make_singular_knm_matrix(
            sim, qx_p2i_prefl, qy_p2i_prefl, qx_p2o, qy_p2o,
            nr1, nr2,
            KnmMirrorNodeDirection.MR22
        )
        # K12
        self._make_singular_knm_matrix(
            sim, qx_p1i_ptrns, qy_p1i_ptrns, qx_p2o, qy_p2o,
            nr1, nr2,
            KnmMirrorNodeDirection.MR12
        )
        # K21
        self._make_singular_knm_matrix(
            sim, qx_p2i_ptrns, qy_p2i_ptrns, qx_p1o, qy_p1o,
            nr1, nr2,
            KnmMirrorNodeDirection.MR21
        )
