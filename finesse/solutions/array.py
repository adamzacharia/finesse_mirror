"""Simulation output"""

import numpy as np
import logging
from .base import BaseSolution

from finesse.detectors import Detector, CCD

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
        self._outputs = {}
        self._num = -1
        self._model = model
        self._units  = []
        self._axes = None

        dtypes = []

        for det in model.detectors:
            dtypes.append((det.name, det.dtype))

        LOGGER.info("Outputting shape=%s dtype=%s", shape, dtypes)

        self._dtype   = np.dtype(dtypes)
        self._outputs = np.zeros(shape, dtype=self._dtype)

    def __getattr__(self, key):
        return self[key]

    def __str__(self):
        return str(self._outputs)

    @property
    def axes(self): return self._axes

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
        return self._Output__outputs.dtype.names

    def expand(self, shape):
        """
        Expands the output buffer by `shape` elements. This will be slow if you
        call repeatedly to increase by just a few elements as the whole array
        is copied into a new block of memory.

        Parameters
        ==========
        shape
            Shape of new array to make
        """
        self._outputs = np.append(self._outputs, np.empty(shape, dtype=self._dtype))

    def __getitem__(self, key):
        if hasattr(key, 'name'):
            return self._outputs[key.name]
        else:
            return self._outputs[key]

    def update(self, index):
        """
        Calling this will compute all detector outputs and add an entry to
        the outputs stored. Calling it multiple times without re-running
        the simulation will result in duplicate entries.

        Parameters
        ==========

        index : (int, ...)
           Index to calculate the outputs for, use tuples of N-size for
           N-dimensional outputs
        """
        for det in self._model.detectors:
            o = det.get_output(self._model.carrier_simulation, self._model.signal_simulation)
            self[det][index] = o

        self._num += 1

    def plot(self, detectors=None, index=None, logx=False, logy=False, show=True):
        import matplotlib.pyplot as plt

        if detectors is None:
            detectors = self._model.detectors

        if isinstance(detectors, str) or isinstance(detectors, Detector):
            detectors = [detectors]

        detector_type_map = {}
        for detector in detectors:
            if isinstance(detector, str):
                detector = self._model.elements[detector]
            if type(detector) in detector_type_map:
                detector_type_map[type(detector)].append(detector)
            else:
                detector_type_map[type(detector)] = [detector]

        figures = {}

        # TODO (sjr) do something different if we have a multi-dimensional parameter scan
        for det_type, det_list in detector_type_map.items():
            if det_type == CCD:
                plot_fn = plt.imshow

                for det in det_list:
                    fig = plt.figure()

                    if index is None: data = self[det]
                    else: data = self[det][index]

                    # TODO (sjr) pass normalisation argument depending upon logx, logy flags
                    plot_fn(
                        np.abs(data),
                        extent=[det.x.min(), det.x.max(), det.y.min(), det.y.max()],
                        origin="lower"
                    )

                    plt.axis(aspect="image")
                    plt.xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
                    plt.ylabel("$y$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
                    # TODO (sjr) colour-bar
                    figures[det_type] = fig
            else:
                fig = plt.figure()

                mag_and_phase = any([det.dtype == np.complex128 for det in det_list])
                if mag_and_phase:
                    mag_ax = fig.add_subplot(211)
                    phase_ax = fig.add_subplot(212)

                if logx and logy:
                    plot_fn = mag_ax.loglog if mag_and_phase else plt.loglog
                elif logx:
                    plot_fn = mag_ax.semilogx if mag_and_phase else plt.semilogx
                elif logy:
                    plot_fn = mag_ax.semilogy if mag_and_phase else plt.semilogy
                else:
                    plot_fn = mag_ax.plot if mag_and_phase else plt.plot

                for det in det_list:
                    if mag_and_phase:
                        plot_fn(self.x1, np.abs(self[det]), label=det.name + " (abs)")
                        mag_ax.set_ylabel(f"Amplitude [{det.unit}]")
                        mag_ax.legend()

                        phase_ax.plot(self.x1, np.angle(self[det]), label=det.name + " (phase)")
                        phase_ax.set_ylabel(f"Phase [deg]")
                        phase_ax.legend()
                    else:
                        plot_fn(self.x1, self[det], label=det.name)

                if not mag_and_phase:
                    plt.legend()

                # TODO (sjr) labels, units -- need to find where to grab x1 info from

                figures[det_type] = fig

        if show:
            plt.show()

        return figures
