"""
Computes the laser power in an interferometer output or the power from an electrical signal.
"""

import logging
import numbers

import numpy as np
import finesse.detectors._pdtypes as pdtypes
from finesse.detectors.compute import dc_pd_output, mixer_pd_output, pd1_DC_output
from finesse.detectors.compute.power import PDWorkspace, PD1Workspace
from finesse.detectors.general import Detector
from finesse.element import model_parameter, Rebuild

LOGGER = logging.getLogger(__name__)


@model_parameter("f", None, Rebuild.Frequencies)
@model_parameter("phase", None, Rebuild.NA)
class PowerDetectorDemod1(Detector):
    """Represents a power detector which calculates the laser power and phase at an output.

    Parameters
    ----------
    name : str
        Name of newly created power detector.

    node : :class:`.Node`
        Node to read output from.

    freqs : [float], optional
        List of mixer demodulation frequencies (in Hz).

    phases : list[float], optional
        List of mixer demodulation phases (in degrees).
    """

    def __init__(self, name, node, f=None, phase=None):
        if f is None:
            raise ValueError("A demodulation frequency must be provided")

        if phase is not None:
            self.__mode = "mixer_real"
            dtype = np.float64
        else:
            self.__mode = "mixer_complex"
            dtype = np.complex128

        self._beats = None

        Detector.__init__(self, name, node, dtype=dtype, unit="W", label="Power")
        self.f = f
        self.phase = phase

    def _get_workspace(self, sims):
        """
        All the sims should have been started now
        When the simulation has started we can grab
        references from all the simulations
        that we will need for computing this output.
        """
        ws = PD1Workspace(self, sims)

        ws.is_f_changing = self.f.is_changing
        ws.is_phase_changing = self.phase.is_changing
        # If no phase defined output complex power
        ws.output_real = self.phase is not None

        for sim in sims:
            if sim.is_audio:
                ws.AC = sims
                ws.ac_node_id = sim.node_id(self._node)
            else:
                ws.DC = sim
                ws.dc_node_id = sim.node_id(self._node)

        ws.homs = ws.DC.model_data.homs_view

        if not ws.is_f_changing and ws.AC is not None:
            # Not changing so is this an audio beat?
            ws.is_audio_mixing = ws.f is ws.AC.model_data.fsig.f

        if ws.is_audio_mixing:
            raise NotImplementedError()
        else:
            ws.set_output_fn(pd1_DC_output)

        if not ws.is_f_changing:
            ws.update_parameter_values()
            # If frequency is fixed then we just precompute the beats
            ws.update_beats()

        return ws


# TODO: DOCUMENT!!! This is a *very* confusing set of calculations.
@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase1", None, Rebuild.Frequencies)
@model_parameter("phase2", None, Rebuild.Frequencies)
@model_parameter("phase3", None, Rebuild.Frequencies)
@model_parameter("phase4", None, Rebuild.Frequencies)
@model_parameter("phase5", None, Rebuild.Frequencies)
@model_parameter("phase6", None, Rebuild.Frequencies)
@model_parameter("phase7", None, Rebuild.Frequencies)
@model_parameter("phase8", None, Rebuild.Frequencies)
@model_parameter("phase9", None, Rebuild.Frequencies)
class PowerDetector(Detector):
    """Represents a power detector which calculates the laser power and phase at an output.

    Parameters
    ----------
    name : str
        Name of newly created power detector.

    node : :class:`.Node`
        Node to read output from.

    freqs : [float], optional
        List of mixer demodulation frequencies (in Hz).

    phases : list[float], optional
        List of mixer demodulation phases (in degrees).
    """

    def __init__(self, name, node, freqs=None, phases=None):
        if freqs is None:
            freqs = []
        if phases is None:
            phases = []

        if not freqs:
            self.__mode = "dc"
            dtype = np.float64
        elif len(phases) == len(freqs):
            self.__mode = "mixer_real"
            dtype = np.float64
        elif len(phases) == len(freqs) - 1:
            self.__mode = "mixer_complex"
            dtype = np.complex128
        else:
            raise ValueError("'phases' must be as long as or one less than 'freqs'")

        self._beats = None

        Detector.__init__(self, name, node, dtype=dtype, unit="W", label="Power")

        if len(freqs) > 9:
            LOGGER.warn("PowerDetector only supports up to 9 demodulations.")
            freqs = freqs[:9]
            phases = phases[:9]

        for i, f in enumerate(freqs):
            setattr(self, f"f{i+1}", f)

        for i, p in enumerate(phases):
            setattr(self, f"phase{i+1}", p)

    def _get_workspace(self, sims):
        """
        All the sims should have been started now
        When the simulation has started we can grab references from all the simulations
        that we will need for computing this output.
        """
        self.__do_p_updates = False
        self.__do_f_updates = False

        if self.__mode != "dc":
            self.__update_freqs_phases()
        else:
            self.__N_demods = 0

        ws = PDWorkspace(
            self,
            sims,
            self.__N_demods,
            self._model._EPSILON0_C,
            self.mask,
            self.__mode == "mixer_complex",
        )

        for sim in sims:
            if sim.is_audio:
                ws.AC = sims
                ws.ac_node_id = sim.node_id(self._node)
            else:
                ws.DC = sim
                ws.dc_node_id = sim.node_id(self._node)

        ws.homs = ws.DC.model_data.homs_view

        return ws

    def __update_freqs_phases(self):
        # Check what will be changing and then make a list of floats/symbols
        # that will need to be converted into a nump
        self.__freqs = []
        self.__phases = []
        self.__max_phase_indices = []

        for i in range(1, 10):
            f = getattr(self, f"f{i}")
            p = getattr(self, f"phase{i}")
            self.__freqs.append(f if f.is_changing else f.eval())
            self.__phases.append(p if p.is_changing else p.eval())

            if p.value == "max":
                if p.is_changing:
                    raise NotImplementedError("Tuning a `max` phase needs to be tested")
                self.__phases[i - 1] = 0
                self.__max_phase_indices.append(i - 1)

            if p.is_changing:
                self.__do_p_updates = True
                if p.value is None:
                    self.__phases[i - 1] = 0

            if f.is_changing:
                self.__do_f_updates = True
                if f.value is None:
                    self.__freqs[i - 1] = 0

        # Count how many non-None frequency elements we have
        Nf = 0
        Np = 0
        for i in range(9):
            if self.__freqs[i] is not None:
                Nf += 1
            if self.__phases[i] is not None:
                Np += 1

        self.__N_demods = Nf
        self.__freqs = self.__freqs[:Nf]
        self.__phases = self.__phases[:Np]
        self.__max_phase_indices = np.array(self.__max_phase_indices, dtype=np.int64)
        self.__np_freqs = np.zeros((Nf,), dtype=np.float64)
        self.__np_phases = np.zeros((Np,), dtype=np.float64)
        self.__np_freqs[:] = self.__freqs
        self.__np_phases[:] = self.__phases
        np.deg2rad(self.__np_phases, out=self.__np_phases)

    def get_output(self, ws):
        if self.__mode == "dc":
            power = dc_pd_output(ws)
            return self.dtype(power)
        else:
            # Casting the list into the numpy array will call float/eval on any symbol
            if self.__do_f_updates:
                self.__np_freqs[:] = self.__freqs
            if self.__do_p_updates:
                self.__np_phases[:] = self.__phases
                self.__np_phases = np.deg2rad(self.__np_phases)

            power = mixer_pd_output(
                ws, self.__np_freqs, self.__np_phases, self.__max_phase_indices
            )
            if self.__mode == "mixer_complex":
                return power
            else:
                return power.real


@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase1", None, Rebuild.Frequencies)
@model_parameter("phase2", None, Rebuild.Frequencies)
@model_parameter("phase3", None, Rebuild.Frequencies)
@model_parameter("phase4", None, Rebuild.Frequencies)
@model_parameter("phase5", None, Rebuild.Frequencies)
@model_parameter("phase6", None, Rebuild.Frequencies)
@model_parameter("phase7", None, Rebuild.Frequencies)
@model_parameter("phase8", None, Rebuild.Frequencies)
@model_parameter("phase9", None, Rebuild.Frequencies)
class CustomPD(PowerDetector):
    """A custom power detector with beat coefficients describing the coupling of modes."""

    def __init__(self, name, node, beats, **kwargs):
        PowerDetector.__init__(self, name, node, **kwargs)

        if isinstance(beats, np.ndarray):
            self._beats = beats
            self._beats_dict = None
        elif isinstance(beats, dict):
            # the field _beats will be replaced by a np array once
            # construct beats is called (this happens automatically
            # when adding a CustomPD object to a model and / or
            # changing the maxtem value of the model)
            self._beats = None
            self._beats_dict = beats

    def construct_beats(self, maxtem=None):
        """Constructs, or re-constructs, the beat coefficients matrix
        based on the value of `maxtem`.

        The underlying generic beats dictionary passed during construction
        is used to generate the beat factor matrix. If a beats matrix was
        passed directly during construction of the CustomPD, then this
        method has no effect.

        Parameters
        ----------
        maxtem : int, optional
            The maximum TEM order to generate the beat coefficients up
            to. Defaults to `None` such that this value is taken from
            the model associated with this detector.
        """
        if self._beats_dict is None:
            return

        if maxtem is None:
            maxtem = self._model.maxtem

            if maxtem is None:
                return

        self._beats = np.zeros((1 + maxtem, 1 + maxtem, 1 + maxtem, 1 + maxtem))

        for (n1, m1, n2, m2), factor in self._beats_dict.items():
            if all(isinstance(k, numbers.Number) for k in (n1, m1, n2, m2)):
                self._beats[int(n1)][int(m1)][int(n2)][int(m2)] = factor
            else:
                if all(k == "x" for k in (m1, m2)) and all(
                    isinstance(k, numbers.Number) for k in (n1, n2)
                ):
                    n1 = int(n1)
                    n2 = int(n2)
                    if n1 > maxtem or n2 > maxtem:
                        continue

                    for i in range(maxtem):
                        self._beats[n1][i][n2][i] = factor
                        self._beats[n2][i][n1][i] = factor
                elif all(k == "x" for k in (n1, n2)) and all(
                    isinstance(k, numbers.Number) for k in (m1, m2)
                ):
                    m1 = int(m1)
                    m2 = int(m2)
                    if m1 > maxtem or m2 > maxtem:
                        continue

                    for i in range(maxtem):
                        self._beats[i][m1][i][m2] = factor
                        self._beats[i][m2][i][m1] = factor


@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase1", None, Rebuild.Frequencies)
@model_parameter("phase2", None, Rebuild.Frequencies)
@model_parameter("phase3", None, Rebuild.Frequencies)
@model_parameter("phase4", None, Rebuild.Frequencies)
@model_parameter("phase5", None, Rebuild.Frequencies)
@model_parameter("phase6", None, Rebuild.Frequencies)
@model_parameter("phase7", None, Rebuild.Frequencies)
@model_parameter("phase8", None, Rebuild.Frequencies)
@model_parameter("phase9", None, Rebuild.Frequencies)
class SplitPD(CustomPD):
    def __init__(self, name, node, direction, **kwargs):
        if direction == "x":
            beats = pdtypes.XSPLIT
        else:
            beats = pdtypes.YSPLIT

        CustomPD.__init__(self, name, node, beats, **kwargs)

        self.__direction = direction
