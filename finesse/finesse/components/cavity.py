"""
Objects defining optical-cavities existing as "node-wrappers"
around components inside a cavity.
"""

from copy import copy
from functools import reduce
import cmath
import numpy as np
import networkx as nx
from finesse import ModelElement
from finesse.utilities import apply_ABCD
from .space import Space
from .beamsplitter import Beamsplitter
from .mirror import Mirror

class Cavity(ModelElement):
    """
    A class representing a cavity-type object in an interferometer
    configuration.

    This class stores the shortest path between the start node
    and end node of the cavity and performs operations on it such
    as setting all the node :class:`.BeamParam` instances along the
    path.
    """
    def __init__(self, name, source_node, target_node):
        """
        Constructs a new `Cavity` instance around the specified
        nodes.

        Parameters
        ----------
        name : str
            Name of newly created `Cavity` instance.

        source_node : :class:`.Node`
            Node that the cavity trace starts from.

        target_node : :class:`.Node`
            Node that the cavity trace ends at, must be associated with
            the same component as `source_node`.
        """
        super().__init__(name)
        if source_node.component != target_node.component:
            raise Exception("Source and target nodes must "
                            "belong to the same component "
                            "in a Cavity instance.")
        self.__source = source_node
        self.__target = target_node
        self.__source_comp = source_node.component
        self.__path = None
        if self._model is not None:
            self.__path = nx.shortest_path(
                self._model.network,
                self.__source,
                self.__target
            )

    def full_path_trace(self):
        """Retrieves an ordered list of the cavity
        path trace.

        The list returned is formatted as `[(node, comp), ...]`
        where `comp` can be any sub-class instance of :class:`.Connector`
        (including :class:`.Space`) and `node` (which is of type :class:`.Node`)
        is an input to `comp`.

        Returns
        -------
        list
            Ordered list of the cavity path trace including nodes,
            components and spaces in the path.
        """
        path_with_comps = [
            (node, node.component)
            for node in self.__path
        ]

        full_path = []
        # retrieve ordered list of nodes with components
        # and spaces in the path - formatted as [(node,
        # comp), ...] where comp can be a Space and node
        # is an input to comp
        for node, comp in path_with_comps:
            if node.is_input:
                full_path.append((node, comp))
            else:
                attached_space = node.attached_space()
                full_path.append((node, attached_space))
        return full_path

    @property
    def path(self):
        """Retrieves a copy of the node path
        of the cavity.

        Returns
        -------
        path : list
            The cavity node path.
        """
        return copy(self.__path)

    @property
    def ABCD(self):
        """The round-trip ABCD matrix/matrices of the cavity.

        If the round-trip matrices are the same for both the
        tangential and sagittal planes then this returns the
        singular round-trip ABCD matrix, otherwise it returns
        a tuple of the (tangential, sagittal) round-trip matrices.

        Returns
        -------
        round_trip_ABCD: :class:`numpy.matrix` (or 2-tuple of)
            The round-trip ABCD matrix/matrices.
        """
        if np.all(np.equal(self.__rt_ABCD_x, self.__rt_ABCD_y)):
            return copy(self.__rt_ABCD_x)
        return (copy(self.__rt_ABCD_x), copy(self.__rt_ABCD_y))

    @property
    def ABCDx(self):
        """Returns the round-trip ABCD matrix
        of the cavity for the tangential plane.

        Returns
        -------
        round_trip_ABCD : :class:`numpy.matrix`
            The tangential plane round-trip ABCD matrix.
        """
        return copy(self.__rt_ABCD_x)

    @property
    def ABCDy(self):
        """Returns the round-trip ABCD matrix
        of the cavity for the sagittal plane.

        Returns
        -------
        round_trip_ABCD : :class:`numpy.matrix`
            The sagittal plane round-trip ABCD matrix.
        """
        return copy(self.__rt_ABCD_y)

    @property
    def round_trip_length(self):
        """Returns the round-trip length of the cavity.

        Returns
        -------
        float
            The length of a single round-trip of the cavity.
        """
        return self.__length

    @property
    def round_trip_gouy(self):
        r"""Returns the accumulated round-trip Gouy phase.

        This is given by,

        .. math::
            \psi_{\mathrm{rt}} = 2\,\arccos{\left( \mathrm{sgn}(B) \sqrt{g} \right)},

        where :math:`B` is the corresponding element of the round-trip
        ABCD matrix and :math:`g` is the cavity stability parameter
        returned by :func:`.Cavity.stability`.

        Returns
        -------
        float
            The accumulated round-trip Gouy phase.
        """
        return self.__rt_gouy

    @property
    def power(self):
        """Returns the steady-state cavity power as a fraction
        of the incoming power.

        Returns
        -------
        float
            The fractional intra-cavity power.
        """
        return self.__power

    @property
    def loss(self):
        """Returns the round-trip loss of the cavity as a
        fraction of the incoming power.

        Returns
        -------
        float
            The fractional loss for round-trip of the cavity.
        """
        return self.__loss

    @property
    def finesse(self):
        r"""Returns the cavity finesse.

        This quantity is defined as,

        .. math::
            \mathcal{F} = \frac{\pi}{2\arcsin{\left(
                \frac{1 - \widetilde{l}}{2\sqrt{\widetilde{l}}}
            \right)
            }},

        where :math:`\widetilde{l} = \sqrt{1 - l}` and :math:`l`
        is the cavity loss.

        Returns
        -------
        float
            The finesse of the cavity.
        """
        return self.__finesse

    @property
    def FSR(self):
        r"""Returns the free-spectral-range (FSR) of the cavity.

        This quantity is defined as,

        .. math::
            \mathrm{FSR} = \frac{c}{L},

        where :math:`c` is the speed of light and :math:`L` is the
        length of the cavity.

        Returns
        -------
        float
            The FSR of the cavity.
        """
        return self.__FSR

    @property
    def FWHM(self):
        r"""Returns the cavity full-width-half-maximum (FWHM).

        This quantity is defined as,

        .. math::
            \mathrm{FWHM} = \frac{\mathrm{FSR}}{\mathcal{F}},

        where :math:`\mathcal{F}` is the cavity finesse.

        Returns
        -------
        float
            The FWHM of the cavity.

        See Also
        --------
        Cavity.FSR : Free-spectral-range of a cavity.
        Cavity.finesse : Finesse of a cavity.
        """
        return self.__FWHM

    @property
    def pole(self):
        r"""Returns the pole-frequency of the cavity.

        This quantity is defined as,

        .. math::
            f_{\mathrm{pole}} = \frac{\mathrm{FWHM}}{2},

        where :math:`\mathrm{FWHM}` is the full-width-half-maximum
        of the cavity.

        Returns
        -------
        float
            The cavity pole-frequency.

        See Also
        --------
        Cavity.FWHM : Full-width at half-maximum (FWHM) of a cavity.
        """
        return self.__pole

    @property
    def mode_separation(self):
        r"""Returns the mode separation frequency of the cavity.

        This is defined by,

        .. math::
            \delta f =
                \begin{cases}
                    \frac{\psi_{\mathrm{rt}}}{2\pi} \Delta f, & \text{if } \psi_{\mathrm{rt}} \leq \pi\\
                    (1 - \frac{\psi_{\mathrm{rt}}}{2\pi}) \Delta f, & \text{if } \psi_{\mathrm{rt}} > \pi,
                \end{cases}

        where :math:`\psi_{\mathrm{rt}}` is the accumulated round-trip Gouy phase
        and :math:`\Delta f` is the FSR of the cavity.

        Returns
        -------
        float
            The cavity mode separation frequency.
        """
        if self.__mode_separation_x == self.__mode_separation_y:
            return self.__mode_separation_x
        return (self.__mode_separation_x, self.__mode_separation_y)

    @property
    def eigenmode(self):
        """The eigenmode(s) of the cavity.

        If the eigenmodes for both the tangential and sagittal planes
        are equal then this will return the singular eigenmode value,
        otherwise it will return a tuple of the (tangential, sagittal)
        eigenmodes.

        Returns
        -------
        eigenmode : complex (or tuple of)
            The eigenmode(s) of the cavity.
        """
        if self.__eigenmode_x == self.__eigenmode_y:
            return self.__eigenmode_x
        return (self.__eigenmode_x, self.__eigenmode_y)

    @property
    def eigenmode_x(self):
        """Returns the eigenmode of the cavity for the tangential plane.

        .. note::
            The return value of this property is a complex number
            which can be directly passed to a :class:`.BeamParam`
            constructor to instantiate an object of this type.

        Returns
        -------
        complex
            The eigenmode of the cavity in the tangential plane.
        """
        return self.__eigenmode_x

    @property
    def eigenmode_y(self):
        """Returns the eigenmode of the cavity for the sagittal plane.

        .. note::
            The return value of this property is a complex number
            which can be directly passed to a :class:`.BeamParam`
            constructor to instantiate an object of this type.

        Returns
        -------
        complex
            The eigenmode of the cavity in the sagittal plane.
        """
        return self.__eigenmode_y

    @property
    def stability(self):
        r"""Computes and returns the stability of the cavity given by
        the :math:`g`-factor:

        .. math::
            g = \frac{A + D + 2}{4},

        where :math:`A` and :math:`D` are the relevant entries of the
        cavity round-trip ABCD matrix. The cavity is stable if the
        following condition is satisfied:

        .. math::
            0 \leq g \leq 1.

        Returns
        -------
        float
            The :math:`g`-factor of the cavity definining its stability.
        """
        if self.__stability_x == self.__stability_y:
            return self.__stability_x
        return (self.__stability_x, self.__stability_y)

    @property
    def is_stable(self):
        """Flag indicating whether the cavity is stable or not.

        Returns
        -------
        bool
            `True` if `0.0 <= self.stability <= 1.0`, `False` otherwise.
        """
        return not (self.__stability_x < 0.0 or self.__stability_x > 1.0
                    or self.__stability_y < 0.0 or self.__stability_y > 1.0)

    def _update_round_trip_length(self):
        full_path = self.full_path_trace()

        rt_L = 0.0
        for from_node, to_comp in full_path:
            if isinstance(to_comp, Space):
                rt_L += to_comp.L
        self.__length = rt_L

    def _update_round_trip_gouy(self):
        _B_x = self.ABCDx[0, 1]
        _B_y = self.ABCDy[0, 1]
        self.__rt_gouy_x = 2.0 * np.arccos(np.sign(_B_x) * np.sqrt(self.__stability_x))
        self.__rt_gouy_y = 2.0 * np.arccos(np.sign(_B_y) * np.sqrt(self.__stability_y))

    def _update_FSR(self):
        self.__FSR = self._model._CLIGHT/self.__length

    def _update_power(self):
        cav_power = 1.0
        full_path = self.full_path_trace()
        for i, (from_node, to_comp) in enumerate(full_path):
            if to_comp == self.__source_comp:
                to_node = full_path[0][0]
            else:
                to_node = full_path[i+1][0]
            if isinstance(to_comp, Mirror):
                if from_node.component == to_node.component: #reflection
                    cav_power *= to_comp.R
                else: # transmission
                    cav_power *= to_comp.T
            elif isinstance(to_comp, Beamsplitter):
                if ((from_node.name == 'n1i' and to_node.name == 'n2o') or
                    (from_node.name == 'n2i' and to_node.name == 'n1o') or
                    (from_node.name == 'n3i' and to_node.name == 'n4o') or
                    (from_node.name == 'n4i' and to_node.name == 'n3o')): # reflection
                    cav_power *= to_comp.R
                else: # transmission
                    cav_power *= to_comp.T
        self.__power = cav_power
        self.__loss = 1.0 - cav_power

    def _update_finesse(self):
        _loss = np.sqrt(1.0 - self.__loss)
        self.__finesse = 0.5*np.pi / np.arcsin(0.5*(1.0 - _loss) / np.sqrt(_loss))

    def _update_FWHM(self):
        self.__FWHM = self.__FSR/self.__finesse

    def _update_pole(self):
        self.__pole = 0.5*self.__FWHM

    def _update_mode_separation(self):
        if self.__rt_gouy_x > np.pi:
            self.__mode_separation_x = (1.0 - 0.5*self.__rt_gouy_x/np.pi)*self.__FSR
        else:
            self.__mode_separation_x = self.__FSR*0.5*self.__rt_gouy_x/np.pi
        if self.__rt_gouy_y > np.pi:
            self.__mode_separation_y = (1.0 - 0.5*self.__rt_gouy_y/np.pi)*self.__FSR
        else:
            self.__mode_separation_y = self.__FSR*0.5*self.__rt_gouy_y/np.pi

    def _update_ABCD(self, set_qs=False):
        full_path = self.full_path_trace()

        if set_qs and full_path[0][0].q is None:
            raise Exception("Starting cavity node beam parameter not set!")

        matrices_x = []
        matrices_y = []
        for i, (from_node, to_comp) in enumerate(full_path):
            if to_comp == self.__source_comp:
                to_node = full_path[0][0]
            else:
                to_node = full_path[i+1][0]

            Mabcd_x = to_comp.ABCD(from_node, to_node, direction='x')
            Mabcd_y = to_comp.ABCD(from_node, to_node, direction='y')

            if not set_qs: continue

            # set the q values for each node in the cavity
            from_space = from_node.attached_space()
            to_space = to_node.attached_space()
            fn_nr = 1.0 if from_space is None else from_space.nr
            tn_nr = 1.0 if to_space is None else to_space.nr
            if np.all(np.equal(Mabcd_x, Mabcd_y)):
                to_node.q = apply_ABCD(
                    Mabcd_x,
                    from_node.q,
                    fn_nr,
                    tn_nr)
            else:
                to_node.qx = apply_ABCD(
                    Mabcd_x,
                    from_node.q,
                    fn_nr,
                    tn_nr
                )
                to_node.qy = apply_ABCD(
                    Mabcd_y,
                    from_node.q,
                    fn_nr,
                    tn_nr
                )
            matrices_x.append(Mabcd_x)
            matrices_y.append(Mabcd_y)
        self.__rt_ABCD_x = reduce(np.dot, matrices_x)
        self.__rt_ABCD_y = reduce(np.dot, matrices_y)

    def _update_eigenmode(self):
        round_trip_Mabcd_x = self.ABCDx
        round_trip_Mabcd_y = self.ABCDy

        _C_x = round_trip_Mabcd_x[1, 0]
        _D_minus_A_x = round_trip_Mabcd_x[1, 1] - round_trip_Mabcd_x[0, 0]
        _minus_B_x = -round_trip_Mabcd_x[0, 1]

        _C_y = round_trip_Mabcd_y[1, 0]
        _D_minus_A_y = round_trip_Mabcd_y[1, 1] - round_trip_Mabcd_y[0, 0]
        _minus_B_y = -round_trip_Mabcd_y[0, 1]

        _sqrt_term_x = cmath.sqrt(_D_minus_A_x * _D_minus_A_x - 4 * _C_x * _minus_B_x)
        upper_x = 0.5*(_D_minus_A_x + _sqrt_term_x)/_C_x
        lower_x = 0.5*(_D_minus_A_x - _sqrt_term_x)/_C_x

        _sqrt_term_y = cmath.sqrt(_D_minus_A_y * _D_minus_A_y - 4 * _C_y * _minus_B_y)
        upper_y = 0.5*(_D_minus_A_y + _sqrt_term_y)/_C_y
        lower_y = 0.5*(_D_minus_A_y - _sqrt_term_y)/_C_y

        self.__eigenmode_x = None
        if np.imag(upper_x) > 0: self.__eigenmode_x = upper_x
        elif np.imag(lower_x) > 0: self.__eigenmode_x = lower_x

        self.__eigenmode_y = None
        if np.imag(upper_y) > 0.0: self.__eigenmode_y = upper_y
        elif np.imag(lower_y) >  0.0: self.__eigenmode_y = lower_y

    def _update_stability(self):
        rt_ABCD_x = self.ABCDx
        _A_x = rt_ABCD_x[0, 0]
        _D_x = rt_ABCD_x[1, 1]
        _m_x = 0.5*(_A_x + _D_x)

        rt_ABCD_y = self.ABCDy
        _A_y = rt_ABCD_y[0, 0]
        _D_y = rt_ABCD_y[1, 1]
        _m_y = 0.5*(_A_y + _D_y)

        self.__stability_x = 0.5*(1 + _m_x)
        self.__stability_y = 0.5*(1 + _m_y)

    def update(self):
        """Performs a full update of this cavity instance, recomputing
        the node path and all parameters.
        """
        self.__path = nx.shortest_path(
            self._model.network,
            self.__source,
            self.__target
        )
        # update all the cavity parameters - order matters here as
        # some parameters depend on others having been computed first
        self._update_ABCD(set_qs=True) # set all node q-values within path
        self._update_eigenmode()
        self._update_stability()
        self._update_round_trip_length()
        self._update_round_trip_gouy()
        self._update_power()
        self._update_finesse()
        self._update_FSR()
        self._update_FWHM()
        self._update_pole()
        self._update_mode_separation()
