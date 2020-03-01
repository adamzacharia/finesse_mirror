"""Simulation output"""

import numpy as np
import logging
from .base import BaseSolution

from finesse.detectors import Detector
from finesse.plotting import plot

LOGGER = logging.getLogger(__name__)


class ArraySolution(BaseSolution):
    """
    This in an object that holds outputs from running a simulation. It is
    essentially a wrapped up Numpy structured array whose named elements are
    the names of outputs in a model.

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
    """

    def __init__(self, model, shape):
        """
        Constructs a new `Output` object from the specified `model`.

        Parameters
        ----------
        model : :class:`.Model`
            Model object to get simulation data from

        shape : :class:`numpy.ndarray`
            The shape of the underlying data array. use a single integer for 1D
            outputs, N-dimensional outputs can be specified by using tuples, i.e.
            (10,5,100) for a 3D array with the requested sizes.
        """
        self._num = -1
        self._model = model
        self._units = []

        if hasattr(shape, "__getitem__"):
            self._axes = len(shape)
        else:
            self._axes = 1

        dtypes = []

        for det in model.detectors:
            dtypes.append((det.name, det.dtype))

        for lock in model.locks:
            dtypes.append((lock.name, np.float64))

        LOGGER.info("Outputting shape=%s dtype=%s", shape, dtypes)

        self._dtype = np.dtype(dtypes)
        self._outputs = np.zeros(shape, dtype=self._dtype)

    def __getattr__(self, key):
        return self[key]

    def __str__(self):
        return str(self._outputs)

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
        return self._outputs.shape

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
        if hasattr(key, "name"):
            key = key.name

        # NOTE: indexing with empty tuple here to avoid handling an array(array(...))
        #       type creature -> this is just a consequence of using structured numpy
        #       arrays where the inner dtype can be a np.ndarray itself
        out = self._outputs[key][()]

        obj = self._model.elements[key]
        if isinstance(obj, Detector) and obj.dtype == np.ndarray:
            # TODO (sjr) Yet again, numpy arrays within the structured array prove
            #            to be a right pain. No simple way (and possibly no way at all)
            #            to mask these kind of outputs for now.
            LOGGER.info(
                "Masking not yet implemented for outputs where "
                "the detector.dtype == np.ndarray"
            )
            return out

        return np.ma.masked_invalid(out)[()]

    def get_stacked_data(self, key):
        """Retrieves the data for the specified detector output `key` as a
        contiguous array (with a dtype equivalent to the detector dtype) of
        all of the sub-arrays for each data point.

        This can be useful for performing numpy array operations (via ufuncs)
        on all of the data, or for comparing / saving the data from this detetor
        as a single block.

        Note that for an ArraySolution object ``out``, this method will simply
        return ``out[key]`` if the dtype of the detector pointed to by `key` is
        not a :class:`numpy.ndarray`.

        Parameters
        ----------
        key : str, :class:`finesse.detectors.Detector`
            The name of the detector or the detector instance itself.

        Returns
        -------
        out : :class:`numpy.ndarray`
            An array of all the data from the detector for every data point.
        """
        data = self[key]

        if data.dtype == object:
            # TODO (sjr) this works for simple cases where we have, e.g., a ScanLine
            #            detector with an xaxis or a CCD with an xaxis, but I'll need
            #            to do something extra for multiple xaxis sweeps with these
            #            detector types
            return np.vstack(data)

        return data

    def update(self, index, mask=False):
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
        for det in self._model.detectors:
            if not mask:
                o = det.get_output(
                    self._model.carrier_simulation, self._model.signal_simulation
                )
            else:
                o = np.nan

            # NOTE: Purposily not using self[det.name][index] here as this
            #       would call __getitem__ which does masking
            self._outputs[det.name][index] = o

        for lock in self._model.locks:
            if not mask:
                fb_sig = lock.feedback_signal
            else:
                fb_sig = np.nan

            self._outputs[lock.name][index] = fb_sig

        self._num += 1

    def plot(
        self,
        detectors=None,
        locks=None,
        index=None,
        log=False,
        logx=False,
        logy=False,
        degrees=True,
        cmap=None,
        figsize_scale=1,
        show=True,
    ):
        """
        See :func:`finesse.plotting.plot`.
        """
        return plot(
            self,
            detectors,
            locks,
            index,
            log,
            logx,
            logy,
            degrees,
            cmap,
            figsize_scale,
            show,
        )
