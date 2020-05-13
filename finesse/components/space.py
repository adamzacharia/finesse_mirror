"""
Space-type objects representing physical distances between components.
"""

import logging
import numpy as np

from finesse.element import model_parameter, Rebuild
from finesse.utilities.maths import transform_q, gouy_phase, complex_equal
from finesse.components.general import Connector, InteractionType
from finesse.components.matrixfill import ConnectionSetting
from finesse.components.modal.space import space_fill, SpaceWorkspace, SpaceConnections
from finesse.components.node import NodeDirection, NodeType, Port


LOGGER = logging.getLogger(__name__)


@model_parameter(
    "L",
    0.0,
    Rebuild.PlaneWave,
    validate="_check_L",
    units="m",
    post_set="_evaluate_abcd_matrices",
)
@model_parameter("nr", 1.0, Rebuild.PlaneWave, validate="_check_nr")
@model_parameter("gouy_x", 0, Rebuild.HOM, units="Deg")
@model_parameter("gouy_y", 0, Rebuild.HOM, units="Deg")
class Space(Connector):
    """Represents a space between two components in the interferometer configuration, with a given \
    length and index of refraction.

    Parameters
    ----------
    name : str, optional
        Name of newly created space.

    portA, portB : :class:`.Port`, optional
        Ports to connect.

    L : float, optional
        Geometric length of newly created :class:`.Space` instance; defaults to 0.

    nr : float, optional
        Index of refraction of newly created :class:`.Space` instance; defaults to 1.0.
    """

    def __init__(self, name=None, portA=None, portB=None, L=0, nr=1.0):
        if (portA is None) != (portB is None):
            LOGGER.warn(
                "Can't construct a space with only one port connected; ignoring ports."
            )
            portA = None
            portB = None

        if portA is not None and not isinstance(portA, Port):
            raise Exception("PortA is not a Port")
        if portA is not None and not isinstance(portB, Port):
            raise Exception("PortB is not a Port")

        if portA is not None and portA.type != NodeType.OPTICAL:
            raise Exception("PortA is not an optical port")
        if portB is not None and portB.type != NodeType.OPTICAL:
            raise Exception("PortB is not an optical port")

        if portA is not None and portB is not None:
            if portA.component._model is not portB.component._model:
                raise Exception("Port A and B are not part of the same model")

        if name is None:
            if portA is not None and portB is not None:
                compA = portA.component.name
                compB = portB.component.name
                name = f"{compA}_{portA.name}__{compB}_{portB.name}"
            else:
                raise ValueError(
                    "Cannot create an unconnected space without providing a name"
                )

        super().__init__(name, SpaceConnections)

        self._add_to_model_namespace = True
        self._namespace = ".spaces"

        self.portA = portA
        self.portB = portB
        self.L = L
        self.nr = nr
        self._gouy_x = 0.0
        self._gouy_y = 0.0
        # Gouy needs to always be tunable, will need to be fixed later
        # When we can tell if the q along the space is changing or not
        self.gouy_x.is_tunable = True
        self.gouy_y.is_tunable = True

        self._add_port("p1", NodeType.OPTICAL)
        self._add_port("p2", NodeType.OPTICAL)

        # Modulation input
        self._add_port("phase_sig", NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)

        if portA is not None and portB is not None:
            self.connect(portA, portB)

        self.__changing_check = set((self.L, self.nr))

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
        self.p1._add_node("i", None, portA.o)
        self.p1._add_node("o", None, portA.i)
        self.p2._add_node("i", None, portB.o)
        self.p2._add_node("o", None, portB.i)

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
        self._register_node_coupling("SIGPHS_P1o", self.phase_sig.i, self.p1.o)
        self._register_node_coupling("SIGPHS_P2o", self.phase_sig.i, self.p2.o)

        # Set up symbolic ABCD matrices
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "x")
        self.__symbolise_ABCD(self.p1.i, self.p2.o, "y")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "x")
        self.__symbolise_ABCD(self.p2.i, self.p1.o, "y")

    def _get_workspace(self, sim):
        _, is_changing = self._eval_parameters()

        refill = (
            (sim.is_audio and sim.model.fsig.f.is_changing)
            or self._model._trace_changed
            or sim.any_frequencies_changing
            or (len(is_changing) and is_changing.issubset(self.__changing_check))
        )

        ws = SpaceWorkspace(self, sim, refill)
        # Set the fill function for this simulation
        ws.set_fill_fn(space_fill)

        ws.connection_settings["P1i_P2o"] = ConnectionSetting.DIAGONAL
        ws.connection_settings["P2i_P1o"] = ConnectionSetting.DIAGONAL
        ws.connection_settings["SIGPHS_P1o"] = ConnectionSetting.DIAGONAL
        ws.connection_settings["SIGPHS_P2o"] = ConnectionSetting.DIAGONAL

        # Initialise the ABCD matrix memory-views
        if sim.is_modal:
            # All couplings and planes give same matrix
            ws.abcd = self.ABCD(self.p1.i, self.p2.o, "x")

        return ws

    def _check_L(self, value):
        if value < 0:
            raise ValueError("Length of a space must not be negative.")

        if self.has_model:
            self._model._retrace_required = True

        return value

    def _check_nr(self, value):
        if value <= 0:
            raise ValueError("Index of refraction must be > 0")

        if self.has_model:
            self._model._retrace_required = True
            # FIXME (sjr) Below doesn't work as _evaluate_abcd_matrices needs to be
            #             called as a post_setter otherwise nr is not updated to
            #             new value yet. Maybe nr should be fixed anyway (not a model
            #             parameter)?
            # if isinstance(self.p1.component, Surface):
            #    self.p1.component._evaluate_abcd_matrices()
            # if isinstance(self.p2.component, Surface):
            #    self.p2.component._evaluate_abcd_matrices()

        return value

    def __symbolise_ABCD(self, from_node, to_node, direction):
        L = self.L.ref
        nr = self.nr.ref

        M_sym = np.array([[1.0, L / nr], [0.0, 1.0]])
        M_num = np.array(M_sym, dtype=np.float64)

        self._abcd_matrices[(from_node, to_node, direction)] = M_sym, M_num

    def ABCD(self, from_node, to_node, direction="x", symbolic=False):
        r"""Computes and returns the ABCD matrix of the space for
        the specified coupling.

        .. _fig_abcd_space_transmission:
        .. figure:: ../images/abcd_spacet.*
            :align: center

        This is given by,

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
        out : :class:`numpy.ndarray`
            The ABCD matrix for this space object.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both
            outputs.
        """
        return super().ABCD(from_node, to_node, direction, symbolic)

    # TODO (sjr) This needs to be Cythonised now
    def _set_gouy_phase(self, sim, force=False):
        if not force and not self._model._trace_changed:
            return

        # get beam parameters
        node_q_map = sim.model.last_trace
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.i]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.o]

        # make sure there are no mismatches across the space
        nr = self.nr.eval()
        qx_p1o_propagated = transform_q(
            self.ABCD(self.p1.i, self.p2.o, "x"), qx_p1o, nr, nr
        )
        qy_p1o_propagated = transform_q(
            self.ABCD(self.p1.i, self.p2.o, "y"), qy_p1o, nr, nr
        )

        if not complex_equal(qx_p2i.q, qx_p1o_propagated):
            raise RuntimeError(
                f"Mismatch in space: {self.name} from {self.p1.i.full_name} -> "
                f"{self.p2.o.full_name}: "
                f"\n\tSTORED qx @ {self.p2.o.full_name} = {qx_p2i}"
                f"\n\tEXPECTED qx = {qx_p1o_propagated}"
                f"\n\t\tgiven qx @ {self.p1.i.full_name} = {qx_p1o},"
                f"\n\t\twith ABCD_x = {self.ABCD(self.p1.i, self.p2.o, 'x').tolist()}"
            )
        if not complex_equal(qy_p2i.q, qy_p1o_propagated):
            raise RuntimeError(
                f"Mismatch in space: {self.name} from p1.o->p2.i: "
                f"\n\tSTORED qx @ {self.p1.o.full_name} = {qy_p2i}"
                f"\n\tEXPECTED qy = {qy_p1o_propagated}"
                f"\n\t\tgiven qy @ {self.p1.i.full_name} = {qy_p1o},"
                f"\n\t\twith ABCD_y = {self.ABCD(self.p1.i, self.p2.o, 'y').tolist()}"
            )

        self.gouy_x = np.rad2deg(abs(gouy_phase(qx_p2i) - gouy_phase(qx_p1o)))
        self.gouy_y = np.rad2deg(abs(gouy_phase(qy_p2i) - gouy_phase(qy_p1o)))
