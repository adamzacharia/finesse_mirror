import logging

import numpy as np

from finesse.detectors import Detector, ComplexCamera, CCD, ScanLine
from finesse.detectors import BeamProperty, BeamPropertyDetector
from finesse.locks import Lock
from finesse.plotting.tools import add_colorbar

LOGGER = logging.getLogger(__name__)

# TODO (sjr) Could do with making a Plotter class here with a goal
#            of reducing code duplication in functions below. It may
#            also allow for some smart stuff like plotting several
#            output objects at once (e.g. Plotter.__init__ could take
#            *args list of ArraySolution objects).
#
#            This is not really a priority though as the below code is
#            working pretty well for the most part, just needs a clean-up
#            at some point.


def plot(
    out,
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
    tight_layout=True,
):
    r"""Plots the outputs from the specified `detectors` of a given solution `out`, or all
    detectors in the executed model if `detectors` is `None`.

    Detectors are sorted by their type and the outputs of each are plotted on their own figure
    accordingly - i.e. all amplitude detector outputs are plotted on one figure, all power detector
    outputs on another figure etc.

    .. note::

        It is recommended to use this function with :func:`finesse.plotting.init`. This then means
        that all figures produced by this function will use matplotlib rcParams corresponding to the
        style selected.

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
    out : :class:`.ArraySolution`
        The solution output object.

    detectors : sequence or str or type or :class:`.Detector`, optional
        An iterable (or singular) of strings (corresponding to detector names), :class:`.Detector`
        instances or detector types. Defaults to `None` so that all detector outputs are plotted.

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
    out : tuple (size 2) of dicts
        A dictionary of `type(detector) : figures` mappings and a dictionary
        of `detector.name : animation` mappings.
    """
    import matplotlib.pyplot as plt

    if detectors is None:
        detectors = out._model.detectors

    elif isinstance(detectors, type) or (
        hasattr(detectors, "__getitem__")
        and all((isinstance(d, type) for d in detectors))
    ):
        if hasattr(detectors, "__getitem__"):
            det_types = detectors
        else:
            det_types = [detectors]

        detectors = list(filter(lambda x: type(x) in det_types), out._model.detectors)

    elif isinstance(detectors, str) or isinstance(detectors, Detector):
        detectors = [detectors]

    detector_type_map = {}
    bp_detector_map = {}
    for detector in detectors:
        if isinstance(detector, str):
            detector = out._model.elements[detector]

        if isinstance(detector, ComplexCamera) and detector.is_auto:
            continue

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

    if locks is None:
        locks = out._model.locks

    for lock in locks:
        if isinstance(lock, str):
            lock = out._model.elements[lock]

        if type(lock) in detector_type_map:
            detector_type_map[type(lock)].append(lock)
        else:
            detector_type_map[type(lock)] = [lock]

    if cmap is None:
        cmap = plt.get_cmap()

    figures = {}
    animations = {}

    for det_prop, det_list in bp_detector_map.items():
        if det_prop == BeamProperty.Q:
            continue

        fig = plt.figure()

        for det in det_list:
            plt.plot(out.x1, out[det], label=det.name)

        if det.label is not None:
            plt.ylabel(f"{det.label} [{det.unit}]")
        plt.legend()

        if out.p1.units:
            plt.xlabel(f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]")
        else:
            plt.xlabel(f"{out.p1.component.name} {out.p1.name}")

        if BeamPropertyDetector in figures:
            figures[BeamPropertyDetector][det_prop] = fig
        else:
            figures[BeamPropertyDetector] = {}

    for det_type, det_list in detector_type_map.items():
        # TODO (sjr) smarting handling of camera plotting based on
        #            probing frequency - i.e. should only plot CCD
        #            output (intensity per unit area) if f is None,
        #            otherwise plot amplitude per unit area and phase
        #            separately as I'm doing now. Note this should just
        #            apply to ScanLine and ComplexCamera plotting.
        if det_type == CCD:
            __plot_cameras_out(
                out, det_list, log, index, degrees, cmap, figures, animations
            )
        elif det_type == ScanLine:
            __plot_scan_lines_out(
                out, det_list, log, index, degrees, cmap, figures, animations
            )
        elif det_type == ComplexCamera:
            __plot_complex_cameras_out(
                out, det_list, log, index, degrees, cmap, figures, animations
            )
        else:
            if not out.axes:
                LOGGER.warn(
                    "No x-axes have been defined, unable to plot the "
                    f"outputs of any detectors of type {det_type}"
                )
            if out.axes == 1:
                __plot_dets_out_1D(
                    out, det_type, det_list, logx, logy, degrees, figures
                )
            elif out.axes == 2:
                __plot_dets_out_2D(out, det_type, det_list, log, degrees, cmap, figures)
            elif out.axes == 3:
                __plot_dets_out_animated(
                    out, det_type, det_list, degrees, cmap, figures, animations
                )
            else:
                LOGGER.warn(f"Unable to produce plots of {out.axes}-dimensional data.")

    for figs_t in figures.values():
        if isinstance(figs_t, dict):
            figs = list(figs_t.values())
        elif isinstance(figs_t, list):
            figs = figs_t
        else:
            figs = [figs_t]

        for fig in figs:
            fig.set_size_inches(figsize_scale * fig.get_size_inches())

            if tight_layout:
                fig.tight_layout()

    if show:
        plt.show()

    return figures, animations


def __plot_dets_out_1D(out, det_type, dets, logx, logy, degrees, figures):
    import matplotlib.pyplot as plt

    fig = plt.figure()

    mag_and_phase = issubclass(det_type, Detector) and any(
        [det.dtype == np.complex128 for det in dets]
    )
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
            plot_fn(out.x1, np.abs(out[det]), label=det.name + " (abs)")
            mag_ax.set_ylabel(r"Amplitude [$\sqrt{W}$]")
            mag_ax.legend()

            phase = np.angle(out[det])
            phase_ax.plot(
                out.x1,
                np.degrees(phase) if degrees else phase,
                label=det.name + " (phase)",
            )
            phase_ax.set_ylabel(f"Phase [{'deg' if degrees else 'rad'}]")
            phase_ax.legend()
        else:
            plot_fn(out.x1, out[det], label=det.name)

    if not mag_and_phase:
        if issubclass(det_type, Detector):  # plotting a detector output
            if det.label is not None:
                plt.ylabel(f"{det.label} [{det.unit}]")
        else:  # plotting a lock feedback signal
            plt.ylabel(f"Feedback signal [a.u.]")
        plt.legend()

    if out.p1.units:
        plt.xlabel(f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]")
    else:
        plt.xlabel(f"{out.p1.component.name} {out.p1.name}")

    figures[det_type] = fig


def __plot_dets_out_2D(out, det_type, dets, log, degrees, cmap, figures):
    import matplotlib.pyplot as plt
    import matplotlib.colors as colors

    for det in dets:
        if isinstance(cmap, dict):
            if det.name in cmap:
                cmap = cmap[det.name]
            elif det_type in cmap:
                cmap = cmap[det_type]
            else:
                LOGGER.info(
                    f"No entry for {det.name} or {det_type} in cmap, "
                    f"using default colormap."
                )
                cmap = plt.get_cmap()

        fig = plt.figure()

        data = out[det]

        extent = [out.x1.min(), out.x1.max(), out.x2.min(), out.x2.max()]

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
                amp_data,
                extent=extent,
                norm=norm,
                origin="lower",
                cmap=cmap,
                aspect="auto",
            )
            add_colorbar(mag_im, label=r"Amplitude [$\sqrt{W}$]")

            phase = np.angle(data)
            phase_im = phase_ax.imshow(
                np.degrees(phase) if degrees else phase,
                extent=extent,
                origin="lower",
                aspect="auto",
                cmap=cmap,
            )
            add_colorbar(phase_im, label=f"Phase [{'deg' if degrees else 'rad'}]")

            if out.p1.units:
                mag_ax.set_xlabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
                phase_ax.set_xlabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
            else:
                mag_ax.set_xlabel(f"{out.p1.component.name} {out.p1.name}")
                phase_ax.set_xlabel(f"{out.p1.component.name} {out.p1.name}")

            if out.p2.units:
                mag_ax.set_ylabel(
                    f"{out.p2.component.name} {out.p2.name} [{out.p2.units}]"
                )
                phase_ax.set_ylabel(
                    f"{out.p2.component.name} {out.p2.name} [{out.p2.units}]"
                )
            else:
                mag_ax.set_ylabel(f"{out.p2.component.name} {out.p2.name}")
                phase_ax.set_ylabel(f"{out.p2.component.name} {out.p2.name}")

        else:
            plt.title(det.name)

            norm = None
            if log:
                norm = colors.LogNorm(vmin=data.min(), vmax=data.max())

            im = plt.imshow(
                data, extent=extent, norm=norm, origin="lower", cmap=cmap, aspect="auto"
            )
            add_colorbar(im, label=f"{det.label} [{det.unit}]")

            if out.p1.units:
                plt.xlabel(f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]")
            else:
                plt.xlabel(f"{out.p1.component.name} {out.p1.name}")

            if out.p2.units:
                plt.ylabel(f"{out.p2.component.name} {out.p2.name} [{out.p2.units}]")
            else:
                plt.ylabel(f"{out.p2.component.name} {out.p2.name}")

        if det_type in figures:
            figures[det_type].append(fig)
        else:
            figures[det_type] = [fig]


def __plot_dets_out_animated(out, det_type, dets, degrees, cmap, figures, animations):
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation

    for det in dets:
        if isinstance(cmap, dict):
            if det.name in cmap:
                cmap = cmap[det.name]
            elif det_type in cmap:
                cmap = cmap[det_type]
            else:
                LOGGER.info(
                    f"No entry for {det.name} or {det_type} in cmap, "
                    f"using default colormap."
                )
                cmap = plt.get_cmap()

        fig = plt.figure()
        extent = [out.x1.min(), out.x1.max(), out.x2.min(), out.x2.max()]
        data = out[det]

        ims = []

        mag_and_phase = det.dtype == np.complex128
        if mag_and_phase:
            mag_ax = fig.add_subplot(211)
            mag_ax.set_title(det.name + " (abs)")
            phase_ax = fig.add_subplot(212)
            phase_ax.set_title(det.name + " (phase)")

            amp_data = np.abs(data)
            phase_data = np.angle(data)
            if degrees:
                phase_data = np.degrees(phase_data)

            init_mag_im = mag_ax.imshow(
                amp_data[0],
                extent=extent,
                origin="lower",
                cmap=cmap,
                aspect="auto",
                animated=True,
            )
            add_colorbar(init_mag_im, label=r"Amplitude [$\sqrt{W}$]")

            init_phase_im = phase_ax.imshow(
                phase_data[0],
                extent=extent,
                origin="lower",
                cmap=cmap,
                aspect="auto",
                animated=True,
            )
            add_colorbar(init_phase_im, label=f"Phase [{'deg' if degrees else 'rad'}]")

            ims.append([init_mag_im, init_phase_im])

            for i in np.arange(1, out.x3.size):
                mag_im = mag_ax.imshow(
                    amp_data[i], extent=extent, cmap=cmap, aspect="auto", animated=True
                )
                phase_im = phase_ax.imshow(
                    phase_data[i],
                    extent=extent,
                    cmap=cmap,
                    aspect="auto",
                    animated=True,
                )
                ims.append([mag_im, phase_im])

            if out.p1.units:
                mag_ax.set_xlabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
                phase_ax.set_xlabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
            else:
                mag_ax.set_xlabel(f"{out.p1.component.name} {out.p1.name}")
                phase_ax.set_xlabel(f"{out.p1.component.name} {out.p1.name}")

            if out.p2.units:
                mag_ax.set_ylabel(
                    f"{out.p2.component.name} {out.p2.name} [{out.p2.units}]"
                )
                phase_ax.set_ylabel(
                    f"{out.p2.component.name} {out.p2.name} [{out.p2.units}]"
                )
            else:
                mag_ax.set_ylabel(f"{out.p2.component.name} {out.p2.name}")
                phase_ax.set_ylabel(f"{out.p2.component.name} {out.p2.name}")
        else:
            plt.title(det.name)

            init_im = plt.imshow(
                data[0], extent=extent, cmap=cmap, aspect="auto", animated=True
            )
            add_colorbar(init_im, label=f"{det.label} [{det.unit}]")
            ims.append([init_im])

            for i in np.arange(1, out.x3.size):
                im = plt.imshow(
                    data[i], extent=extent, cmap=cmap, aspect="auto", animated=True
                )
                ims.append([im])

            if out.p1.units:
                plt.xlabel(f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]")
            else:
                plt.xlabel(f"{out.p1.component.name} {out.p1.name}")

            if out.p2.units:
                plt.ylabel(f"{out.p2.component.name} {out.p2.name} [{out.p2.units}]")
            else:
                plt.ylabel(f"{out.p2.component.name} {out.p2.name}")

        animations[det.name] = animation.ArtistAnimation(
            fig, ims, interval=50, blit=True
        )

        if det_type in figures:
            figures[det_type].append(fig)
        else:
            figures[det_type] = [fig]


def __plot_scan_lines_out(out, dets, log, index, degrees, cmap, figures, animations):
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation
    import matplotlib.colors as colors

    if out.axes > 2:
        LOGGER.warn(f"Skipping {ScanLine} plots as more than 2 axes have been defined.")
        return

    if out.axes == 0:
        fig = plt.figure()

    for det in dets:
        if out.axes > 0:
            fig = plt.figure()

        mag_ax = fig.add_subplot(211)
        phase_ax = fig.add_subplot(212, sharex=mag_ax)

        if det.direction == "x":
            x = det.x
        else:
            x = det.y

        if out.axes == 0:
            if log:
                mag_ax_plot_fn = mag_ax.semilogy
            else:
                mag_ax_plot_fn = mag_ax.plot

            mag_ax_plot_fn(x, np.abs(out[det]), label=det.name)
            mag_ax.set_ylabel(r"Amplitude [$\sqrt{W}$ px]")
            mag_ax.legend()

            phase = np.angle(out[det])
            phase_ax.plot(x, np.degrees(phase) if degrees else phase, label=det.name)
            phase_ax.set_ylabel(f"Phase [{'deg' if degrees else 'rad'}]")
            phase_ax.legend()
        elif out.axes == 1:
            data = np.vstack(out[det][:])
            extent = [x.min(), x.max(), out.x1.min(), out.x1.max()]

            amp_data = np.abs(data)

            norm = None
            if log:
                norm = colors.LogNorm(vmin=amp_data.min(), vmax=amp_data.max())

            mag_im = mag_ax.imshow(
                amp_data,
                extent=extent,
                norm=norm,
                origin="lower",
                cmap=cmap,
                aspect="auto",
            )
            add_colorbar(mag_im, label=r"Amplitude [$\sqrt{W}$ px]")

            phase = np.angle(data)
            phase_im = phase_ax.imshow(
                np.degrees(phase) if degrees else phase,
                extent=extent,
                origin="lower",
                aspect="auto",
                cmap=cmap,
            )
            add_colorbar(phase_im, label=f"Phase [{'deg' if degrees else 'rad'}]")

            if out.p1.units:
                mag_ax.set_ylabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
                phase_ax.set_ylabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
            else:
                mag_ax.set_xlabel(f"{out.p1.component.name} {out.p1.name}")
                phase_ax.set_xlabel(f"{out.p1.component.name} {out.p1.name}")

            if ScanLine in figures:
                figures[ScanLine].append(fig)
            else:
                figures[ScanLine] = [fig]
        else:
            data = out[det]
            extent = [x.min(), x.max(), out.x1.min(), out.x1.max()]

            ims = []

            init_mag_im = mag_ax.imshow(
                np.abs(np.vstack(data[0][:])),
                extent=extent,
                origin="lower",
                cmap=cmap,
                aspect="auto",
                animated=True,
            )
            add_colorbar(init_mag_im, label=r"Amplitude [$\sqrt{W}$ px]")

            form_txt = (
                lambda idx: f"{out.p2.component.name} {out.p2.name} = {out.x2[idx]:.3e}"
            )
            units_txt = f" [{out.p2.units}]" if out.p2.units else ""

            m_txt_handle = mag_ax.text(
                0.8,
                0.95,
                form_txt(0) + units_txt,
                ha="center",
                va="center",
                transform=mag_ax.transAxes,
                color="white",
            )

            init_phase_data = np.angle(np.vstack(data[0][:]))
            if degrees:
                init_phase_data = np.degrees(init_phase_data)

            init_phase_im = phase_ax.imshow(
                init_phase_data,
                extent=extent,
                origin="lower",
                cmap=cmap,
                aspect="auto",
                animated=True,
            )
            add_colorbar(init_phase_im, label=f"Phase [{'deg' if degrees else 'rad'}]")

            p_txt_handle = phase_ax.text(
                0.8,
                0.95,
                form_txt(0) + units_txt,
                ha="center",
                va="center",
                transform=phase_ax.transAxes,
                color="white",
            )

            ims.append([init_mag_im, init_phase_im, m_txt_handle, p_txt_handle])

            for i in np.arange(1, out.x2.size):
                mag_im = mag_ax.imshow(
                    np.abs(np.vstack(data[i][:])),
                    extent=extent,
                    cmap=cmap,
                    aspect="auto",
                    animated=True,
                )

                m_txt_handle = mag_ax.text(
                    0.8,
                    0.95,
                    form_txt(i) + units_txt,
                    ha="center",
                    va="center",
                    transform=mag_ax.transAxes,
                    color="white",
                )

                phase_data = np.angle(np.vstack(data[i][:]))
                if degrees:
                    phase_data = np.degrees(phase_data)

                phase_im = phase_ax.imshow(
                    phase_data, extent=extent, cmap=cmap, aspect="auto", animated=True,
                )

                p_txt_handle = phase_ax.text(
                    0.8,
                    0.95,
                    form_txt(i) + units_txt,
                    ha="center",
                    va="center",
                    transform=phase_ax.transAxes,
                    color="white",
                )

                ims.append([mag_im, phase_im, m_txt_handle, p_txt_handle])

            if out.p1.units:
                mag_ax.set_ylabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
                phase_ax.set_ylabel(
                    f"{out.p1.component.name} {out.p1.name} [{out.p1.units}]"
                )
            else:
                mag_ax.set_ylabel(f"{out.p1.component.name} {out.p1.name}")
                phase_ax.set_ylabel(f"{out.p1.component.name} {out.p1.name}")

            animations[det.name] = animation.ArtistAnimation(
                fig, ims, interval=50, blit=True
            )

            if ScanLine in figures:
                figures[ScanLine].append(fig)
            else:
                figures[ScanLine] = [fig]

    plt.xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")

    if out.axes == 0:
        figures[ScanLine] = fig


def __plot_cameras_out(out, dets, log, index, degrees, cmap, figures, animations):
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation
    import matplotlib.colors as colors

    for det in dets:
        det_type = type(det)
        if isinstance(cmap, dict):
            if det.name in cmap:
                cmap = cmap[det.name]
            elif det_type in cmap:
                cmap = cmap[det_type]
            else:
                LOGGER.info(
                    f"No entry for {det.name} or {det_type} in cmap, "
                    f"using default colormap."
                )
                cmap = plt.get_cmap()

        fig = plt.figure()
        ax = fig.add_subplot(111)
        extent = [det.x.min(), det.x.max(), det.y.min(), det.y.max()]

        cb_label = det.name
        if det_type == CCD:
            cb_label += r" [$\sqrt{W}$ px]"
        else:
            cb_label += f" [{'deg' if degrees else 'rad'}]"

        if index is None and out.axes:
            if out.axes == 2:
                LOGGER.warn(
                    f"Skipping {det_type} plot for {det.name} as multiple "
                    "axes have been defined."
                )
                continue

            ims = []

            all_data = out[det]

            # need to do an initial plot on first data point to create
            # the colorbar - this then gets updated when the image changes
            init_im = plt.imshow(all_data[0].T, extent=extent, cmap=cmap, animated=True)
            add_colorbar(init_im, label=cb_label)

            form_txt = (
                lambda idx: f"{out.p1.component.name} {out.p1.name} = {out.x1[idx]:.3f}"
            )
            units_txt = f"\n[{out.p1.units}]" if out.p1.units else ""

            txt_handle = plt.text(
                0.8,
                0.95,
                form_txt(0) + units_txt,
                ha="center",
                va="center",
                transform=ax.transAxes,
                color="white",
            )

            ims.append([init_im, txt_handle])

            for i in np.arange(1, out.x1.size):
                im = plt.imshow(all_data[i].T, extent=extent, cmap=cmap, animated=True)
                txt_handle = plt.text(
                    0.8,
                    0.95,
                    form_txt(i) + units_txt,
                    ha="center",
                    va="center",
                    transform=ax.transAxes,
                    color="white",
                )
                ims.append([im, txt_handle])

            plt.xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
            plt.ylabel("$y$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")

            animations[det.name] = animation.ArtistAnimation(
                fig, ims, interval=50, blit=True,
            )
        else:
            if index is not None:
                data = out[det][index]
            else:
                data = out[det]

            norm = None
            if log:
                norm = colors.LogNorm(vmin=data.min(), vmax=data.max())

            im = plt.imshow(
                data.T, extent=extent, norm=norm, cmap=cmap,
            )  # origin="lower")

            plt.axis(aspect="image")
            plt.xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
            plt.ylabel("$y$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")

            add_colorbar(im, label=cb_label)

        if det_type in figures:
            figures[det_type].append(fig)
        else:
            figures[det_type] = [fig]


def __plot_complex_cameras_out(
    out, dets, log, index, degrees, cmap, figures, animations
):
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation
    import matplotlib.colors as colors

    for det in dets:
        if isinstance(cmap, dict):
            if det.name in cmap:
                cmap = cmap[det.name]
            elif ComplexCamera in cmap:
                cmap = cmap[ComplexCamera]
            else:
                LOGGER.info(
                    f"No entry for {det.name} or {ComplexCamera} in cmap, "
                    f"using default colormap."
                )
                cmap = plt.get_cmap()

        fig = plt.figure()
        extent = [det.x.min(), det.x.max(), det.y.min(), det.y.max()]

        ccd_ax = fig.add_subplot(211)
        ccd_ax.set_title(det.name + " (abs)")
        pcam_ax = fig.add_subplot(212)
        pcam_ax.set_title(det.name + " (phase)")

        if index is None and out.axes:
            if out.axes == 2:
                LOGGER.warn(
                    f"Skipping {ComplexCamera} plot for {det.name} as multiple "
                    "axes have been defined."
                )
                continue

            amp_data = np.abs(out[det])

            # need to do an initial plot on first data point to create
            # the colorbar - this then gets updated when the image changes
            init_ccd_im = ccd_ax.imshow(
                amp_data[0].T, extent=extent, cmap=cmap, animated=True
            )
            add_colorbar(init_ccd_im, label=det.name + r" Amplitude [$\sqrt{W}$ px]")

            first_phase_data = np.angle(out[det][0])
            if degrees:
                first_phase_data = np.degrees(first_phase_data)
            init_phase_im = pcam_ax.imshow(
                first_phase_data.T, extent=extent, cmap=cmap, animated=True
            )
            add_colorbar(
                init_phase_im,
                label=det.name + f" Phase [{'deg' if degrees else 'rad'}]",
            )
            ims = [[init_ccd_im, init_phase_im]]

            for i in np.arange(1, out.x1.size):
                ccd_im = ccd_ax.imshow(
                    amp_data[i].T, extent=extent, cmap=cmap, animated=True
                )
                ith_phase_data = np.angle(out[det][i])
                if degrees:
                    ith_phase_data = np.degrees(ith_phase_data)
                phase_im = pcam_ax.imshow(
                    ith_phase_data.T, extent=extent, cmap=cmap, animated=True
                )
                ims.append([ccd_im, phase_im])

            for ax in (ccd_ax, pcam_ax):
                ax.set_xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
                ax.set_ylabel("$y$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")

            animations[det.name] = animation.ArtistAnimation(
                fig, ims, interval=50, blit=True,
            )
        else:
            if index is not None:
                amp_data = np.abs(out[det][index])
                phase_data = np.angle(out[det][index])
            else:
                amp_data = np.abs(out[det])
                phase_data = np.angle(out[det])

            if degrees:
                phase_data = np.degrees(phase_data)

            norm = None
            # if log:
            #    norm = colors.LogNorm(vmin=data.min(), vmax=data.max())
            ccd_im = ccd_ax.imshow(amp_data.T, extent=extent, norm=norm, cmap=cmap,)
            add_colorbar(ccd_im, label=det.name + r" Amplitude [$\sqrt{W}$ px]")

            phase_im = pcam_ax.imshow(
                phase_data.T, extent=extent, norm=norm, cmap=cmap,
            )
            add_colorbar(
                phase_im, label=det.name + f" Phase [{'deg' if degrees else 'rad'}]"
            )

            for ax in (ccd_ax, pcam_ax):
                ax.axis(aspect="image")
                ax.set_xlabel("$x$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")
                ax.set_ylabel("$y$ " + "[$w_0$]" if det.is_waist_scaled else "[m]")

        if ComplexCamera in figures:
            figures[ComplexCamera].append(fig)
        else:
            figures[ComplexCamera] = [fig]
