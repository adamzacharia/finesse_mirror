"""Simulation output"""

import numpy as np
import logging
from .base import BaseSolution

from finesse.detectors import Detector, CCD
from finesse.detectors import BeamProperty, BeamPropertyDetector
from finesse.plotting.tools import add_colorbar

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
        ----------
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
        ----------

        index : (int, ...)
           Index to calculate the outputs for, use tuples of N-size for
           N-dimensional outputs
        """
        for det in self._model.detectors:
            o = det.get_output(self._model.carrier_simulation, self._model.signal_simulation)
            self[det][index] = o

        self._num += 1

    def plot(
        self, detectors=None,
        index=None,
        log=False, logx=False, logy=False, degrees=True,
        cmap=None, figsize_scale=1,
        show=True
    ):
        r"""Plots the outputs from the specified `detectors`, or all detectors in the executed
        model if `detectors` is `None`.

        Detectors are sorted by their type and the outputs of each are plotted on their own figure
        accordingly - i.e. all amplitude detector outputs are plotted on one figure, all power detector
        outputs on another figure etc.

        .. note::

            It is recommended to use this method alongside the features of the :mod:`finesse.plotting`
            sub-module. This then means that all figures produced by this function will use matplotlib
            rcParams corresponding to the style selected with :func:`finesse.plotting.use`.

            For example::

                import finesse
                finesse.plotting.init()

                model = finesse.parse(\"""
                l L0 P=1

                s s0 L0.p1 ITM.p1

                m ITM R=0.99 T=0.01 Rc=inf
                s CAV ITM.p2 ETM.p1 L=1
                m ETM R=0.99 T=0.01 Rc=10

                maxtem 4

                gauss L0.p1.o q=(-0.4+2j)
                cav FP ITM.p2.o ITM.p2.i

                xaxis &L0.f (-100M) 100M 1000 lin

                ad ad00 ETM.p1.i f=&L0.f n=0 m=0
                ad ad02 ETM.p1.i f=&L0.f n=0 m=2

                pd C ETM.p1.i
                \""")
                model.run().plot(logy=True, figsize_scale=2)

            will produce two figures (one for the power-detector output and another for the
            amplitude detectors) which use rcParams from the `default` style-sheet. Using
            `figsize_scale` here then scales these figures whilst keeping the proportions
            defined in this style-sheet constant.

        .. rubric:: Multi-dimensional scan plotting behaviour

        If multiple parameters have been scanned in the underlying model associated
        with this solution object, then the form of the resulting plots produced here
        will depend on a number of options:

        - If two parameters have been scanned then all non-CCD detector ouputs will be plotted
          on separate image plot figures. All CCD plots will be ignored.
        - If a single parameter has been scanned and `index` is not specified then all CCD detector
          outputs will be plotted on separate animated figures. Or if `index` is specified, then
          all CCD detector outputs will be plotted on separate image plot figures *at the specified index
          of the scanned axis*.

        Parameters
        ----------
        detectors : sequence or str or :class:`.Detector`, optional
            An iterable of strings (corresponding to detector names) or :class:`.Detector`
            instances. Defaults to `None` so that all detector outputs are plotted.

        index : int, optional
            Applicable only for multi-dimensional analyses. Specifies which index of the run
            to plot an image plot for. Defaults to `None`. For details on the behaviour see
            the "Multi-dimensional scan plotting behaviour" section above.

        log : bool, optional
            Use log-log scale. Also applies to image plots so that colours are normalised
            on a log-scale between limits of image data. Defaults to `False`.

        logx : bool, optional
            Use log-scale on x-axis if appropriate, defaults to `False`.

        logy : bool, optional
            Use log-scale on y-axis if appropriate, defaults to `False`.

        degrees : bool, optional
            Plots angle and phase outputs in degrees, defaults to `True`.

        figsize_scale : scalar, optional
            Scales the size of all produced figures by a fixed amount. This has the advantage
            of keeping the original figure proportions intact.

        show : bool, optional
            Shows all the produced figures if true, defaults to `True`.

        Returns
        -------
        figures : dict
            A dictionary of `type(detector) : figures` mappings.
        """
        import matplotlib.pyplot as plt

        if detectors is None:
            detectors = self._model.detectors

        # TODO (sjr) allow detectors arg to be a Detector type (or list of)
        if isinstance(detectors, str) or isinstance(detectors, Detector):
            detectors = [detectors]

        detector_type_map = {}
        bp_detector_map = {}
        for detector in detectors:
            if isinstance(detector, str):
                detector = self._model.elements[detector]
            if isinstance(detector, BeamPropertyDetector):
                if detector.detecting in bp_detector_map:
                    bp_detector_map[detector.detecting].append(detector)
                else:
                    bp_detector_map[detector.detecting] = [detector]
            else:
                if type(detector) in detector_type_map:
                    detector_type_map[type(detector)].append(detector)
                else:
                    detector_type_map[type(detector)] = [detector]

        if cmap is None:
            cmap = plt.get_cmap()

        figures = {}

        for det_prop, det_list in bp_detector_map.items():
            if det_prop == BeamProperty.Q:
                continue

            fig = plt.figure()

            for det in det_list:
                plt.plot(self.x1, self[det], label=det.name)

            if det.label is not None:
                plt.ylabel(f"{det.label} [{det.unit}]")
            plt.legend()

            if self.p1.units:
                plt.xlabel(f"{self.p1.component.name} {self.p1.name} [{self.p1.units}]")
            else:
                plt.xlabel(f"{self.p1.component.name} {self.p1.name}")

            if BeamPropertyDetector in figures:
                figures[BeamPropertyDetector][det_prop] = fig
            else:
                figures[BeamPropertyDetector] = {}

        for det_type, det_list in detector_type_map.items():
            if det_type == CCD:
                self.__plot_cameras_out(det_list, log, index, cmap, figures)
            else:
                if not 'x1' in self.__dict__:
                    LOGGER.warn("No x-axis has been defined, cannot plot outputs "
                               f"of any detector of type: {det_type}.")
                    continue

                if 'x2' in self.__dict__:
                    self.__plot_dets_out_2D(
                        det_type, det_list, log, degrees, cmap, figures
                    )

                elif 'x3' in self.__dict__:
                    # TODO (sjr) animated image plots
                    pass

                else:
                    figures[det_type] = self.__plot_dets_out_1D(det_list, logx, logy, degrees)

        if figsize_scale != 1:
            for figs_t in figures.values():
                if isinstance(figs_t, dict):
                    figs = list(figs_t.values())
                elif isinstance(figs_t, list):
                    figs = figs_t
                else:
                    figs = [figs_t]

                for fig in figs:
                    fig.set_size_inches(figsize_scale * fig.get_size_inches())

        if show:
            plt.show()

        return figures

    def __plot_dets_out_1D(self, dets, logx, logy, degrees):
        import matplotlib.pyplot as plt

        fig = plt.figure()

        mag_and_phase = any([det.dtype == np.complex128 for det in dets])
        if mag_and_phase:
            mag_ax = fig.add_subplot(211)
            phase_ax = fig.add_subplot(212, sharex=mag_ax)

        if logx and logy:
            plot_fn = mag_ax.loglog if mag_and_phase else plt.loglog
        elif logx:
            plot_fn = mag_ax.semilogx if mag_and_phase else plt.semilogx
        elif logy:
            plot_fn = mag_ax.semilogy if mag_and_phase else plt.semilogy
        else:
            plot_fn = mag_ax.plot if mag_and_phase else plt.plot

        for det in dets:
            if mag_and_phase:
                plot_fn(self.x1, np.abs(self[det]), label=det.name + " (abs)")
                mag_ax.set_ylabel(r"Amplitude [$\sqrt{W}$]")
                mag_ax.legend()

                phase = np.angle(self[det])
                phase_ax.plot(self.x1, np.degrees(phase) if degrees else phase, label=det.name + " (phase)")
                phase_ax.set_ylabel(f"Phase [{'deg' if degrees else 'rad'}]")
                phase_ax.legend()
            else:
                plot_fn(self.x1, self[det], label=det.name)

        if not mag_and_phase:
            if det.label is not None:
                plt.ylabel(f"{det.label} [{det.unit}]")
            plt.legend()

        if self.p1.units:
            plt.xlabel(f"{self.p1.component.name} {self.p1.name} [{self.p1.units}]")
        else:
            plt.xlabel(f"{self.p1.component.name} {self.p1.name}")

        return fig

    def __plot_dets_out_2D(self, det_type, dets, log, degrees, cmap, figures):
        import matplotlib.pyplot as plt
        import matplotlib.colors as colors

        for det in dets:
            if isinstance(cmap, dict):
                if det.name in cmap:
                    cmap = cmap[det.name]
                elif det_type in cmap:
                    cmap = cmap[det_type]
                else:
                    LOGGER.info(f"No entry for {det.name} or {det_type} in cmap, "
                                f"using default colormap.")
                    cmap = plt.get_cmap()

            fig = plt.figure()

            data = self[det]

            extent = [self.x1.min(), self.x1.max(), self.x2.min(), self.x2.max()]

            mag_and_phase = det.dtype == np.complex128
            if mag_and_phase:
                mag_ax = fig.add_subplot(211)
                mag_ax.set_title(det.name + " (abs)")
                phase_ax = fig.add_subplot(212)
                phase_ax.set_title(det.name + " (phase)")

                amp_data = np.abs(data)
                norm = None
                if log:
                    norm = colors.LogNorm(vmin=amp_data.min(), vmax=amp_data.max())

                mag_im = mag_ax.imshow(
                    np.abs(data), extent=extent, norm=norm, origin='lower',
                    cmap=cmap, aspect='auto'
                )
                add_colorbar(mag_im, label=r"Amplitude [$\sqrt{W}$]")

                phase = np.angle(data)
                phase_im = phase_ax.imshow(
                    np.degrees(phase) if degrees else phase,
                    extent=extent, origin='lower', aspect='auto',
                    cmap=cmap
                )
                add_colorbar(phase_im, label=f"Phase [{'deg' if degrees else 'rad'}]")

                if self.p1.units:
                    mag_ax.set_xlabel(f"{self.p1.component.name} {self.p1.name} [{self.p1.units}]")
                    phase_ax.set_xlabel(f"{self.p1.component.name} {self.p1.name} [{self.p1.units}]")
                else:
                    mag_ax.set_xlabel(f"{self.p1.component.name} {self.p1.name}")
                    phase_ax.set_xlabel(f"{self.p1.component.name} {self.p1.name}")

                if self.p2.units:
                    mag_ax.set_ylabel(f"{self.p2.component.name} {self.p2.name} [{self.p2.units}]")
                    phase_ax.set_ylabel(f"{self.p2.component.name} {self.p2.name} [{self.p2.units}]")
                else:
                    mag_ax.set_ylabel(f"{self.p2.component.name} {self.p2.name}")
                    phase_ax.set_ylabel(f"{self.p2.component.name} {self.p2.name}")

            else:
                plt.title(det.name)

                norm = None
                if log:
                    norm = colors.LogNorm(vmin=data.min(), vmax=data.max())

                im = plt.imshow(
                    data, extent=extent, norm=norm, origin='lower',
                    cmap=cmap, aspect='auto'
                )
                add_colorbar(im, label=f"{det.label} [{det.unit}]")

                if self.p1.units:
                    plt.xlabel(f"{self.p1.component.name} {self.p1.name} [{self.p1.units}]")
                else:
                    plt.xlabel(f"{self.p1.component.name} {self.p1.name}")

                if self.p2.units:
                    plt.ylabel(f"{self.p2.component.name} {self.p2.name} [{self.p2.units}]")
                else:
                    plt.ylabel(f"{self.p2.component.name} {self.p2.name}")

            fig.tight_layout()
            if det_type in figures:
                figures[det_type].append(fig)
            else:
                figures[det_type] = [fig]

    def __plot_cameras_out(self, dets, log, index, cmap, figures):
        import matplotlib.pyplot as plt
        import matplotlib.animation as animation
        import matplotlib.colors as colors

        for det in dets:
            if isinstance(cmap, dict):
                if det.name in cmap:
                    cmap = cmap[det.name]
                elif CCD in cmap:
                    cmap = cmap[CCD]
                else:
                    LOGGER.info(f"No entry for {det.name} or {CCD} in cmap, "
                                f"using default colormap.")
                    cmap = plt.get_cmap()

            fig = plt.figure()
            extent=[det.x.min(), det.x.max(), det.y.min(), det.y.max()]

            if index is None:
                # NOTE have to check __dict__ directly here otherwise __getitem__ is
                #      called if hasattr(self, 'x1') is used
                if not 'x1' in self.__dict__:
                    data = self[det]
                else:
                    if 'x2' in self.__dict__:
                        LOGGER.warn(f"Skipping CCD plot for {det.name} as multiple "
                                    "axes have been defined.")
                        continue

                    ims = []

                    # need to do an initial plot on first data point to create
                    # the colorbar - this then gets updated when the image changes
                    init_im = plt.imshow(
                        np.abs(self[det][0]),
                        extent=extent,
                        animated=True
                    )
                    add_colorbar(init_im, label=det.name + r" [$\sqrt{W}$ px]")
                    ims.append([init_im])

                    for i in np.arange(1, self.x1.size):
                        im = plt.imshow(
                            np.abs(self[det][i]),
                            extent=extent,
                            animated=True
                        )
                        ims.append([im])

                    plt.xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
                    plt.ylabel("$y$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
                    # TODO (sjr) return a dict of det_name : animation_handle alongside
                    #            the figures dict already returned by ArraySolution.plot
                    ani = animation.ArtistAnimation(
                        fig, ims,
                        interval=50,
                        blit=True,
                    )
                    continue
            else:
                data = self[det][index]

            amp_data = np.abs(data)
            norm = None
            if log:
                norm = colors.LogNorm(vmin=amp_data.min(), vmax=amp_data.max())

            im = plt.imshow(
                amp_data,
                extent=extent,
                norm=norm,
                origin="lower"
            )

            plt.axis(aspect="image")
            plt.xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
            plt.ylabel("$y$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")

            add_colorbar(im, label=det.name + r" [$\sqrt{W}$ px]")

            if CCD in figures:
                figures[CCD].append(fig)
            else:
                figures[CCD] = [fig]
