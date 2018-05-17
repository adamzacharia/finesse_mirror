"""
Dielectric interface type components representing physical mirrors.
"""

from .general import Connector
import numpy as np

class Mirror(Connector):
    """
    A class representing a mirror optical component with associated
    properties such as reflectivity, tuning and radius of curvature.
    """
    def __init__(self, name, R=0.5, T=0.5, phi=0, Rc=np.inf):
        """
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

        Rc : float or container of two floats
            The radius of curvature of the mirror (in metres), default
            is a flat mirror (`Rc=np.inf`). Astigmatic mirrors can also
            be set with `(Rcx, Rcy)`.
        """
        super().__init__(name)

        self.R = R
        self.T = T
        self.phi = phi

        if hasattr(Rc, "__getitem__"):
            self.Rcx = Rc[0]
            self.Rcy = Rc[1]
        else:
            self.Rcx = Rc
            self.Rcy = Rc

        # Here we register that fact this component will
        # want to have some nodes as well as
        # the couplings between them
        self._register_node(1, True)
        self._register_node(1, False)
        self._register_node(2, True)
        self._register_node(2, False)

        self._register_node_coupling("a11", 1, 1)
        self._register_node_coupling("a22", 2, 2)
        self._register_node_coupling("a12", 1, 2)
        self._register_node_coupling("a21", 2, 1)

    @property
    def R(self):
        return self.__r**2

    @R.setter
    def R(self, value):
        self.__r = np.sqrt(value)

    @property
    def T(self):
        return self.__t**2

    @T.setter
    def T(self, value):
        self.__t = np.sqrt(value)
        self.__it = 1j * self.__t

    @property
    def L(self):
        return 1 - self.__r**2 - self.__t**2

    @property
    def phi(self):
        return self.__phi

    @phi.setter
    def phi(self, value):
        self.__phi = value
        rad_phi = np.deg2rad(self.__phi)
        self.__tuning = np.exp(2j * rad_phi)
        self.__ctuning = self.__tuning.conj()

    @property
    def Rc(self):
        """
        The radius of curvature of the mirror
        in metres. If the mirror is astigmatic it returns
        both curvatures.

        Returns
        -------
        float or tuple
            if Rcx == Rcy, the radius of curvature, :math:`R_c` of the mirror.
            if Rcx != Rcy, a tuple (:math:`R_cx`, :math:`R_cy`) of the mirror.
        """
        if self.__Rcx == self.__Rcy:
            return self.__Rcx
        else:
            return (self.__Rcx, self.__Rcy)

    @Rc.setter
    def Rc(self, value):
        self.__Rcx = value
        self.__Rcy = value

    @property
    def Rcx(self): return self.__Rcx
    @Rcx.setter
    def Rcx(self, value): self.__Rcx = value

    @property
    def Rcy(self): return self.__Rcy
    @Rcy.setter
    def Rcy(self, value): self.__Rcy = value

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
        from_node : finesse.components.node.Node
            Node to trace from.

        to_node : finesse.components.node.Node
            Node to trace to.

        model : finesse.components.model.Model
            Reference to model the mirror has been added to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x'.

        Returns
        -------
        np.matrix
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

        if from_node.port == 2: # see opposite curvature
            Rc = -Rc

        if from_node.port == to_node.port: # reflection
            nr = from_node.attached_space().nr

            return np.matrix(
                [
                    [1.0, 0.0],
                    [-2*nr/Rc, 1.0]
                ]
            )
        # transmission
        fn_space = from_node.attached_space()
        tn_space = to_node.attached_space()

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
            np.multiply(self.__r * self.__tuning, self.K11, out=sim[(self, 'a11', freq, freq)][:])
            np.multiply(self.__r * self.__ctuning, self.K22, out=sim[(self, 'a22', freq, freq)][:])
            np.multiply(self.__it, self.K12, out=sim[(self, 'a12', freq, freq)][:])
            np.multiply(self.__it, self.K21, out=sim[(self, 'a21', freq, freq)][:])
