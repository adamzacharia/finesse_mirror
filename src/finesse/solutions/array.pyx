# cython: profile=True
"""Simulation output"""

import numpy as np
cimport numpy as np
import logging
import cython

from collections import Iterable
from finesse.plotting import Plotter
from finesse.components.matrixfill cimport DetectorWorkspace
from finesse.detectors.compute.camera cimport (
    CCDWorkspace, CCDLineWorkspace, FieldCameraWorkspace, FieldLineWorkspace
)
from finesse.solutions.base cimport BaseSolution

from cpython.ref cimport PyObject, Py_XINCREF, Py_XDECREF
from libc.stdlib cimport calloc, free

LOGGER = logging.getLogger(__name__)

from collections.abc import Set, Iterable

class ArraySolutionSet(Set):
    """
    A set of Arraysolution. Outputs from mutliple similar ArraySolutions
    can be returned.
    """
    def __init__(self, solutions):
        if not isinstance(solutions, Iterable):
            raise Exception(f"{solutions} is not iterable")
        if not all(isinstance(_, ArraySolution) for _ in solutions):
            raise Exception(f"Solutions {solutions} must all be of type ArraySolution")
        if not all(_.outputs == solutions[0].outputs for _ in solutions[1:]):
            raise Exception(f"Solutions {solutions} must have the same outputs")

        self.solutions = lst = []
        for value in solutions:
            if value not in lst:
                lst.append(value)

    def __iter__(self):
        return iter(self.solutions)

    def __contains__(self, value):
        return value in self.solutions

    def __len__(self):
        return len(self.solutions)

    def __getitem__(self, key):
        return np.vstack(tuple(_[key] for _ in self.solutions))

    @property
    def outputs(self):
        return self.solutions[0].outputs

cdef class ArraySolution(BaseSolution):
    """Holds outputs from running a simulation.

    This is essentially a wrapped up Numpy structured array whose named elements are the names of
    outputs in a model.

    Detectors are stored in the array by their name. So you can use::

        output['detector_name']

    or, if the key has an attribute called `name` (as all Finesse.detectors do)
    it will use that, so using::

        output[ifo.detector]

    will return the same values.

    The underlying storage format is a Numpy structured array. You can select
    runs by::

        output[ifo.detector][a:b:c]

    where `a:b:c` is your slice. Or you can select multiple outputs with::

        output[['det1', 'det2']][a:b:c]

    Parameters
    ----------
    name : str
        Name to give to this analysis

    parents : :class:`.BaseSolution`
        Parent solutions that have preceeded this solution being calculated. Can be
        `None`.

    model : :class:`.Model`
        Model object to get simulation data from

    shape : :class:`numpy.ndarray`
        The shape of the underlying data array. use a single integer for 1D
        outputs, N-dimensional outputs can be specified by using tuples, i.e.
        (10,5,100) for a 3D array with the requested sizes.
    """
    def __cinit__(self, *args, **kwargs):
        self.workspaces = NULL
        self.masked = False

    def __dealloc__(self):
        if self.workspaces != NULL:
            for i in range(self.num_workspaces):
                if self.workspaces[i] != NULL:
                    Py_XDECREF(self.workspaces[i])

            free(self.workspaces)
            self.workspaces = NULL

    def __init__(self, name, parents, model, shape, xs, params):
        cdef Py_ssize_t i

        super().__init__(name, parents)
        self._model = model
        self._num = -1
        self._units = []
        self.empty = False  # tree drawing fill circle
        self.x = tuple(xs)
        self.params = tuple(params)

        if hasattr(shape, "__getitem__"):
            self._axes = len(shape)
        else:
            self._axes = 1

        dtypes = []

        for det in model.detectors:
            dtypes.append((det.name, det.dtype, det.dtype_shape))

        LOGGER.info("Outputting shape=%s dtype=%s", shape, dtypes)

        self._dtype = np.dtype(dtypes)
        self._outputs = np.zeros(shape, dtype=self._dtype)

        # Setup the workspace pointers
        self.num_workspaces = len(model._detector_workspaces)

        if self.num_workspaces > 0:
            self.workspaces = <PyObject**>calloc(self.num_workspaces, sizeof(PyObject*))
            if not self.workspaces:
                raise MemoryError()

            for i in range(self.num_workspaces):
                owner = model._detector_workspaces[i].owner
                self.workspaces[i] = <PyObject*>model._detector_workspaces[i]
                Py_XINCREF(self.workspaces[i])
                (<DetectorWorkspace?>self.workspaces[i]).flatiter = self._outputs[owner.name].flat

    def __getattr__(self, key):
        try:
            if key[0] == 'x':
                idx = int(key[1:])
                if 1 < idx > len(self.x):
                    raise IndexError(f"Can only select x1 to x{len(self.x)}")
                return self.x[idx-1]
            if key[0] == 'p':
                idx = int(key[1:])
                if 1 < idx > len(self.params):
                    raise IndexError(f"Can only select p1 to p{len(self.params)}")
                return self.params[idx-1]
        except ValueError:
            pass

    @property
    def data(self):
        return self._outputs

    @property
    def axes(self):
        return self._axes

    @property
    def entries(self):
        """
        The number of outputs that have been stored in here so far
        """
        return self._num + 1

    @property
    def shape(self):
        return self.data.shape

    @property
    def outputs(self):
        """
        Returns all the outputs that have been stored.
        """
        return self._outputs.dtype.names

    def expand(self, shape):
        """
        Expands the output buffer by `shape` elements. This will be slow if you
        call repeatedly to increase by just a few elements as the whole array
        is copied into a new block of memory.

        Parameters
        ----------
        shape
            Shape of new array to make
        """
        self._outputs = np.append(self._outputs, np.empty(shape, dtype=self._dtype))

    def __getitem__(self, key):
        try:
            if not isinstance(key, str) and isinstance(key, Iterable) and len(key) == 1:
                key = key[0]

            if hasattr(key, "name"):
                key = key.name

            # NOTE: indexing with empty tuple here to handle noxaxis type outputs
            out = self._outputs[key][()]
            if self.masked:
                return np.ma.masked_invalid(out)[()]
            else:
                return out

        except (ValueError, IndexError, TypeError):
            return super().__getitem__(key)

    @cython.boundscheck(False)
    @cython.initializedcheck(False)
    @cython.wraparound(False)
    cpdef int update(self, int index, bint mask):
        """
        Calling this will compute all detector outputs and add an entry to
        the outputs stored. Calling it multiple times without re-running
        the simulation will result in duplicate entries.

        Parameters
        ----------

        index : (int, ...)
           Index to calculate the outputs for, use tuples of N-size for
           N-dimensional outputs

        mask : boolean
            Sets the `index` of all outputs to `np.nan` if true. This should
            be used when a recoverable invalidity has occurred at some point
            in the scan of a parameter of a simulation - e.g. invalid beam
            tracing due to instabilities.
        """
        cdef:
            Py_ssize_t i
            DetectorWorkspace dws

        for i in range(self.num_workspaces):
            dws = <DetectorWorkspace> self.workspaces[i]
            # FIXME (sjr) It would be nice to avoid having to do this but this
            #             will require a Cython implementation which can handle
            #             setting the array elements to np arrays (returned by
            #             the below camera types)
            #             -> not too necessary though as this for sure will not be
            #                a bottleneck in any camera simulation
            if isinstance(
                dws,
                (CCDWorkspace,
                    CCDLineWorkspace,
                    FieldCameraWorkspace,
                    FieldLineWorkspace)
            ):
                # TODO (sjr) Implement output masking for these detector types
                if not self._axes:
                    self._outputs[dws.owner.name] = dws.get_output()
                # FIXME (sjr) This doesn't work for simulations with multiple axes
                #             currently as index is the flattened axes index I think
                #             so it will go out of bounds
                else:
                    self._outputs[dws.owner.name][index] = dws.get_output()
            else:
                self.masked = mask
                if mask:
                    dws.flatiter[index] = np.nan
                else:
                    dws.flatiter[index] = dws.get_output()

        self._num += 1

    def plot(
        self,
        detectors=None,
        log=False,
        logx=False,
        logy=False,
        degrees=True,
        cmap=None,
        figsize_scale=1,
        show=True,
    ):
        """
        See :mod:`finesse.plotting.plot`.
        """
        plotter = Plotter(self)
        plotter.scale = figsize_scale

        return plotter.plot(detectors, log, logx, logy, degrees, cmap, show,)
