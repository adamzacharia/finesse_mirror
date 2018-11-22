"""
Dielectric interface type components representing physical mirrors.
"""

from .general import Surface
import numpy as np

class Mirror(Surface):
    """
    A class representing a mirror optical component with associated
    properties such as reflectivity, tuning and radius of curvature.
    """
    def __init__(self, name, **kwargs):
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

        phi : float, optional
            Tuning of the mirror (in degrees), default is 0.0.

        Rc : float or container of two floats, optional
            The radius of curvature of the mirror (in metres), default
            is a flat mirror (`Rc=np.inf`). Astigmatic mirrors can also
            be set with `(Rcx, Rcy)`.
        """
        # TODO: move argument handling for Beamsplitter and Mirror
        #       to Surface.__init__
        R = 0.5
        T = 0.5
        phi = 0.0
        Rc = np.inf

        # handling reflectivity / transmissivity / loss args
        if 'R' in kwargs and 'T' in kwargs:
            R = kwargs['R']
            T = kwargs['T']
        elif 'R' in kwargs and 'L' in kwargs:
            R = kwargs['R']
            T = 1.0 - kwargs['L'] - R
        elif 'T' in kwargs and 'L' in kwargs:
            T = kwargs['T']
            R = 1.0 - kwargs['L'] - T

        # handling other args
        if "phi" in kwargs: phi = kwargs["phi"]
        if "rc" in kwargs: Rc = kwargs["rc"]

        super().__init__(name, R, T, phi, Rc)

        # input and output optical fields at port 1 (Front face)
        self._register_opt_node("a1i", self.n1, "input")
        self._register_opt_node("a1o", self.n1, "output")
        # input and output optical fields at port 2 (Back face)
        self._register_opt_node("a2i", self.n2, "input")
        self._register_opt_node("a2o", self.n2, "output")
        
        # Optic to optic couplings
        self._register_node_coupling("a1i->a1o", self.n1.i, self.n1.o)
        self._register_node_coupling("a2i->a2o", self.n2.i, self.n2.o)
        self._register_node_coupling("a1i->a2o", self.n1.i, self.n2.o)
        self._register_node_coupling("a2i->a1o", self.n2.i, self.n1.o)

        # Mirror motion couplings   
        self._register_port('mech', 'mechanical') # axial motion
        self._register_mech_node("z", self.ports.motions)
        # At some future point...
        #self._register_mech_node("yaw", self.ports.motion)
        #self._register_mech_node("pitch", self.ports.motion)
        
        # Optic to motion couplings
        self._register_node_coupling("a1i->z", self.n1.i, self.mech.z)
        self._register_node_coupling("a2i->z", self.n2.i, self.mech.z)
        self._register_node_coupling("a1o->z", self.n1.o, self.mech.z)
        self._register_node_coupling("a2o->z", self.n2.o, self.mech.z)
        # motion to optic coupling: phase coupling on reflection
        self._register_node_coupling("z->a1o", self.mech.z, self.n1.o)
        self._register_node_coupling("z->a2o", self.mech.z, self.n2.o)

    @property
    def phi(self):
        r"""The microscopic tuning of the mirror (in degrees).

        Also stores :math:`\exp{(2\phi i)}` for convenience.

        :getter: Returns the mirror tuning.
        :setter: Sets the mirror tuning.
        """
        return self._phi

    @phi.setter
    def phi(self, value):
        #super().phi = value
        self._phi = value
        rad_phi = np.radians(self._phi)
        self.__tuning = np.exp(2j * rad_phi)
        self.__ctuning = self.__tuning.conj()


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
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x'.

        Returns
        -------
        out : :class:`numpy.matrix`
            The ABCD matrix for the mirror.

        Raises
        ------
        Exception
            If either `from_node` or `to_node` are not in ``self.nodes.values()``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        self._ABCD_prechecks(from_node, to_node)

        if direction == 'x':
            Rc = self.Rcx
        else:
            Rc = self.Rcy

        if from_node.port == 2 and Rc > 0.0: # see opposite curvature
            Rc = -Rc

        if from_node.port == to_node.port: # reflection
            nr = from_node.attached_space.nr

            return np.matrix(
                [
                    [1.0, 0.0],
                    [-2*nr/Rc, 1.0]
                ]
            )
        # transmission
        fn_space = from_node.attached_space
        tn_space = to_node.attached_space

        nr1 = 1.0 if fn_space is None else fn_space.nr
        nr2 = 1.0 if tn_space is None else tn_space.nr

        return np.matrix(
            [
                [1.0, 0.0],
                [(nr2 - nr1)/Rc, 1.0]
            ]
        )

    def _on_build(self, sim):
        self.K11 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K12 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K21 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K22 = np.eye(len(sim.homs), dtype=np.complex128)

    def _fill_matrix(self, sim):
        for freq in sim.frequencies.values():
            np.multiply(self._r * self.__tuning, self.K11, out=sim[(self, 'a11', freq, freq)][:])
            np.multiply(self._r * self.__ctuning, self.K22, out=sim[(self, 'a22', freq, freq)][:])
            np.multiply(self._it, self.K12, out=sim[(self, 'a12', freq, freq)][:])
            np.multiply(self._it, self.K21, out=sim[(self, 'a21', freq, freq)][:])
            
            np.multiply(self._it, self.K21, out=sim[(self, 'z', freq, freq)][:])
