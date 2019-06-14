"""
Space-type objects representing physical distances between components.
"""

import numpy as np
import logging

from finesse.components import Connector, NodeType, Surface
from .general import InteractionType
from .node import NodeDirection

LOGGER = logging.getLogger(__name__)


class Space(Connector):
    """
    A class representing a space between two components in the
    interferometer configuration, with a given length and index
    of refraction.
    """

    def __init__(self, name=None, portA=None, portB=None, L=0, nr=1):
        """
        Constructs a new instance of `Space` with the specified properties.

        Parameters
        ----------
        name : str, optional
            Name of newly created :class:`.Space` instance.

        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect

        L : float, optional
            Length of newly created :class:`.Space` instance, default is 0.0.

        nr : float, optional
            Index of refraction of newly created :class:`.Space` instance,
            default is unity.
        """
        if (portA is None) != (portB is None):
            LOGGER.warn("Can't construct a space with only one port "
                        "connected, ignoring ports.")
            portA = None
            portB = None

        if portA is not None and portA.type != NodeType.OPTICAL:
            raise Exception("PortA argument is not an optical port")
        if portB is not None and portB.type != NodeType.OPTICAL:
            raise Exception("PortB argument is not an optical port")

        if name is None:
            if portA is not None and portB is not None:
                compA = portA.component.name
                compB = portB.component.name
                name = f"{compA}_{portA.name}__{compB}_{portB.name}"
            else:
                raise ValueError("Cannot create an unconnected space without "
                                 "providing a name")

        super().__init__(name)

        self.nr = nr
        self.L = L

        self._add_port('n1', NodeType.OPTICAL)
        self._add_port('n2', NodeType.OPTICAL)

        # Modulation input
        self._add_port('phase_sig', NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)

        if portA is not None and portB is not None:
            self.connect(portA, portB)

    def connect(self, portA, portB):
        """
        Sets the ports of this `Space`.

        Parameters
        ----------
        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect
        """
        # From the Space's perspective the input and output
        # nodes are swapped around for its ports
        self.n1._add_node('i', None, portA.o)
        self.n1._add_node('o', None, portA.i)
        self.n2._add_node('i', None, portB.o)
        self.n2._add_node('o', None, portB.i)

        self._register_node_coupling(
            self.n1.i,
            self.n2.o,
            interaction_type=InteractionType.TRANSMISSION,
            forced_name=f'{self.name}.n1.i->{self.name}.n2.o')
        self._register_node_coupling(
            self.n2.i,
            self.n1.o,
            interaction_type=InteractionType.TRANSMISSION,
            forced_name=f'{self.name}.n2.i->{self.name}.n1.o')

        base_conn_str = f'{self.name}.{self.phase_sig.name}.i->{self.name}'
        self._register_node_coupling(self.phase_sig.i,
                                     self.n1.o,
                                     forced_name=f'{base_conn_str}.n1.o')
        self._register_node_coupling(self.phase_sig.i,
                                     self.n2.o,
                                     forced_name=f'{base_conn_str}.n2.o')

    @property
    def L(self):
        """Length of the space (in metres).

        :getter: Returns the length of the space.
        :setter: Sets the length of the space.
        """
        return self.__L

    @L.setter
    def L(self, value):
        self.__L = value
        self._recompute_abcd = True
        if self._model is not None:
            self._model._retrace_required = True

    @property
    def nr(self):
        """
        Index of refraction of the space.

        :getter: Returns the refractive index of the space.
        :setter: Sets the refractive index of the space.
        """
        return self.__nr

    @nr.setter
    def nr(self, value):
        self.__nr = value
        self._recompute_abcd = True
        # inform connected mirrors/beamsplitters that they
        # need to recompute ABCD matrices now
        if self._model is not None:
            if isinstance(self.n1.component, Surface):
                self.n1.component._recompute_abcd = True
            if isinstance(self.n2.component, Surface):
                self.n2.component._recompute_abcd = True
            self._model._retrace_required = True

    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of this space
        component. This is given by,

        .. math::
            M = \begin{pmatrix}
                    1 & \frac{L}{n_r} \\
                    0 & 1
                \end{pmatrix},

        where :math:`L` is the length of the space and :math:`n_r` is
        the index of refraction.

        Parameters
        ----------
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x'. Note
            the ABCD matrix returned is dimension-independent for a
            space, thus this method will return the same result for both
            'x' and 'y'.

        Returns
        -------
        out : :class:`numpy.matrix`
            The ABCD matrix for this space object.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both
            outputs.
        """
        if not self._recompute_abcd:
            return self.__abcd_matrices.get((from_node, to_node, direction), None)

        self._ABCD_prechecks(from_node, to_node)
        M = np.matrix([[1.0, self.L / self.nr], [0.0, 1.0]])
        self._store_ABCD(M, from_node, to_node, direction)
        return M

    def _on_build(self, sim):
        # TODO: ddb why doesn't this get called??
        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        # TODO: ddb this should be in _on_build
        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)

        for freq in sim.frequencies:
            a = self.__I * np.exp(
                -2j * np.pi * self.nr * self.L * freq.f / sim.model._CLIGHT)
            sim[(self, 'n1.i->n2.o', freq, freq)][:] = a
            sim[(self, 'n2.i->n1.o', freq, freq)][:] = a

        if sim.is_audio:
            if self.phase_sig.enabled:
                self._fill_space_phase_signal(sim, carrier)

    def _fill_space_phase_signal(self, sim, carrier):
        f0 = sim.model._CLIGHT / sim.model.lambda0
        kc = 2 * np.pi / sim.model.lambda0  # Carrier wavenumber

        c_n1_i = carrier.out[carrier.field(self.n1.i)]
        c_n2_i = carrier.out[carrier.field(self.n2.i)]

        for freq in sim.frequencies:
            ks = kc * (1 + freq.order * sim.model.fsig.f / f0)

            if freq.order < 0:
                # Need to conjugate the carrier as we carry the conjugate of
                # the lower sideband everywhere.
                c_n1_i = c_n1_i.conj()
                c_n2_i = c_n2_i.conj()

            factor = 0.25 * (kc / ks) * np.sin(ks * self.nr * self.L)
            factor *= np.exp(1j * (-np.pi / 2 + (kc + ks) * self.nr * self.L))

            np.multiply(c_n1_i * factor,
                        self.__I,
                        out=sim[(self, "phase_sig.i->n1.o", None, freq)][:])
            np.multiply(c_n2_i * factor,
                        self.__I,
                        out=sim[(self, "phase_sig.i->n2.o", None, freq)][:])
