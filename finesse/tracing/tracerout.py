"""
Output data structure for non-utility beam trace executions.
"""

from collections import OrderedDict
from copy import deepcopy

from ..components.node import QSetMode
from ..gaussian import BeamParam

class TracerOut(object):
    """
    A class storing the output of a simulation beam trace. Primarily
    a wrapper around a dictionary, `data`, which stores the nodes
    of a model as keys and tuples of (qx, qy, :class:`.QSetMode`) as
    values.
    """
    def __init__(self):
        """Constructs a new instance of `TraceOut` with an empty
        `data` dictionary.
        """
        self.__data = OrderedDict() # stores nodes as keys and (qx, qy, QSetMode) as values

    def __str__(self):
        from tabulate import tabulate
        table = []
        for node, (qx, qy, qsm) in self.data.items():
            table.append([node, qx, qy, qsm])
        return tabulate(
            table,
            ["Optical node", "qx", "qy", "Set mode"],
            tablefmt="fancy_grid",
            missingval="None"
        )

    def __deepcopy__(self, memo):
        result = type(self)()
        memo[id(self)] = result
        for k, v in self.__dict__.items():
            setattr(result, k, deepcopy(v, memo))
        return result

    @property
    def data(self):
        """The underlying dictionary which stores the nodes of a model as keys
        and tuples of (qx, qy, :class:`.QSetMode`) as the mapped type.

        :getter: Returns the data dictionary (read-only)."""
        return self.__data

    @property
    def data_qx(self):
        """A copy of the underlying `data` dictionary but with only
        the tangential plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 tangential plane beam parameters (read-only).
        """
        qxs = OrderedDict()
        for node, (qx, _, _) in self.data.items():
            qxs[node] = qx
        return qxs

    @property
    def data_qy(self):
        """A copy of the underlying `data` dictionary but with only
        the sagittal plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 sagittal plane beam parameters (read-only).
        """
        qys = OrderedDict()
        for node, (_, qy, _) in self.data.items():
            qys[node] = qy
        return qys

    def _reset(self, node):
        for i in range(2):
            self.__data[node][i].q = None
        self.__data[node][2] = QSetMode.NOTSET
