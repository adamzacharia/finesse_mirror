"""
Output data structure for non-utility beam trace executions.
"""

from collections import OrderedDict, namedtuple
from copy import deepcopy

import numpy as np

from finesse.components.node import QSetMode
from finesse.gaussian import BeamParam
from finesse.utilities import SI, SI_VALUE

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
        self.__informative = OrderedDict()
        self.__astigmatism = any([qx != qy for qx, qy, _ in self.__data.values()])
        for node, (qx, qy, _) in self.__data.items():
            if self.__astigmatism:
                self.__informative[node] = (qx, qx.w, qx.gouy(), qy, qy.w, qy.gouy())
            else:
                self.__informative[node] = (qx, qx.w, qx.gouy())

    def __str__(self):
        from tabulate import tabulate
        table = []
        headers = ["Optical node"]
        if self.__astigmatism:
            headers.extend(["Beam parameter qx (tangential)", "Beam size [cm]", "Gouy phase [deg]",
                            "Beam parameter qy (sagittal)", "Beam size [cm]", "Gouy phase [deg]"])
            for node, (qx, w_x, gouy_x, qy, w_y, gouy_y) in self.__informative.items():
                gouy_x = np.degrees(gouy_x)
                gouy_y = np.degrees(gouy_y)
                w_x /= SI_VALUE[SI.CENTI]
                w_y /= SI_VALUE[SI.CENTI]
                table.append([node, qx, w_x, gouy_x, qy, w_y, gouy_y])
        else:
            headers.extend(["Beam parameter q", "Beam size [cm]", "Gouy phase [deg]"])

            for node, (q, w, gouy) in self.__informative.items():
                gouy_x = np.degrees(gouy)
                w /= SI_VALUE[SI.CENTI]
                table.append([node, q, w, gouy])

        return tabulate(table, headers, tablefmt="fancy_grid", missingval="None")

    def __deepcopy__(self, memo):
        result = type(self)(deepcopy(self.__data))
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
