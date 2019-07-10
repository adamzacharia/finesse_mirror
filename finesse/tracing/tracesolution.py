"""
Output data structure for non-utility beam trace executions.
"""

from collections import OrderedDict, namedtuple
from copy import deepcopy

from finesse.components.node import QSetMode
from finesse.gaussian import BeamParam

TraceDataEntry = namedtuple("TraceDataEntry", "qx qy set_mode")


# TODO (sjr) use this object for both simulation and utility traces - i.e. get
#            rid of the BeamTrace class and make Model.beam_trace_path return
#            a TraceSolution object instead
class TraceSolution(object):
    """
    A class storing the output of a simulation beam trace. Primarily
    a wrapper around a dictionary, `data`, which stores the nodes
    of a model as keys and tuples of (qx, qy, :class:`.QSetMode`) as
    values.
    """
    def __init__(self, trace_results):
        """Constructs a new instance of `TraceSolution`."""
        self.__data = trace_results # stores nodes as keys and (qx, qy, QSetMode) as values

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

    def __getitem__(self, node):
        return self.__data[node]

    def get(self, node, default=None):
        return self.__data.get(node, default)

    @property
    def data_qx(self):
        """A copy of the underlying `data` dictionary but with only
        the tangential plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 tangential plane beam parameters (read-only).
        """
        qxs = OrderedDict()
        for node, (qx, _, _) in self.__data.items():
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
        for node, (_, qy, _) in self.__data.items():
            qys[node] = qy
        return qys
