"""
Photodiode quantum noise detector.
"""

import numpy as np
from finesse.detectors.compute.quantum import (
    QND0Workspace,
    QNDNWorkspace,
    QShot0Workspace,
    QShot1Workspace,
    QShotNWorkspace,
    QuantumNoiseDetectorWorkspace,
)
from finesse.detectors.general import Detector, NoiseDetector
from finesse.components.general import NoiseType
from finesse.parameter import model_parameter, Rebuild


class QuantumNoiseDetector(Detector, NoiseDetector):
    """
    Represents a quantum noise detector with no RF demodulations.

    It calculates the amplitude spectral density of the photocurrent
    noise of a photodiode output demodulated at the signal frequency.

    Parameters
    ----------
    name : str
        Name of newly created quantum noise detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name, node):
        Detector.__init__(
            self, name, node, dtype=np.float64, unit="1/sqrt(Hz)", label="ASD"
        )
        NoiseDetector.__init__(self, NoiseType.QUANTUM)

        self._request_selection_vector(name)

    def _get_workspace(self, sims):
        ws = QND0Workspace(self, sims)
        ws.update_parameter_values()
        return ws


@model_parameter("f", "Frequency", None, Rebuild.Frequencies)
@model_parameter("phase", "Phase", None, Rebuild.NA)
class QuantumNoiseDetectorDemod1(Detector, NoiseDetector):
    """
    Represents a quantum noise detector with 1 RF demodulation.

    It calculates the amplitude spectral density of the photocurrent
    noise of a photodiode output demodulated at the signal frequency.

    Parameters
    ----------
    name : str
        Name of newly created quantum noise detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name, node, f, phase):
        Detector.__init__(
            self, name, node, dtype=np.float64, unit="1/sqrt(Hz)", label="ASD"
        )
        NoiseDetector.__init__(self, NoiseType.QUANTUM)

        self.f = f
        self.phase = phase

        self._request_selection_vector(name)

    def _get_workspace(self, sims):
        ws = QNDNWorkspace(self, sims, 1)
        ws.update_parameter_values()
        return ws


@model_parameter("f1", "Frequency", None, Rebuild.Frequencies)
@model_parameter("f2", "Frequency", None, Rebuild.Frequencies)
@model_parameter("phase1", "Phase", None, Rebuild.NA)
@model_parameter("phase2", "Phase", None, Rebuild.NA)
class QuantumNoiseDetectorDemod2(Detector, NoiseDetector):
    """
    Represents a quantum noise detector with 2 RF demodulations.

    It calculates the amplitude spectral density of the photocurrent
    noise of a photodiode output demodulated at the signal frequency.

    Parameters
    ----------
    name : str
        Name of newly created quantum noise detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name, node, f1, phase1, f2, phase2):
        Detector.__init__(
            self, name, node, dtype=np.float64, unit="1/sqrt(Hz)", label="ASD"
        )
        NoiseDetector.__init__(self, NoiseType.QUANTUM)

        self.f1 = f1
        self.f2 = f2
        self.phase1 = phase1
        self.phase2 = phase2

        self._request_selection_vector(name)

    def _get_workspace(self, sims):
        ws = QNDNWorkspace(self, sims, 2)
        ws.update_parameter_values()
        return ws


class QuantumShotNoiseDetector(Detector):
    """
    Represents a quantum shot noise detector with no RF demodulations.

    It calculates the amplitude spectral density of the photocurrent
    noise of a photodiode output demodulated at the signal frequency,
    considering only vacuum noise contributions (ignoring radiation
    pressure and squeezing effects).

    Parameters
    ----------
    name : str
        Name of newly created quantum shot noise detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name, node):
        Detector.__init__(
            self, name, node, dtype=np.float64, unit="1/sqrt(Hz)", label="ASD"
        )

    def _get_workspace(self, sims):
        ws = QShot0Workspace(self, sims)
        ws.update_parameter_values()
        return ws


@model_parameter("f", "Frequency", None, Rebuild.Frequencies)
@model_parameter("phase", "Phase", None, Rebuild.NA)
class QuantumShotNoiseDetectorDemod1(Detector):
    """
    Represents a quantum shot noise detector with 1 RF demodulation.

    It calculates the amplitude spectral density of the photocurrent
    noise of a photodiode output demodulated at the signal frequency,
    considering only vacuum noise contributions (ignoring radiation
    pressure and squeezing effects).

    Parameters
    ----------
    name : str
        Name of newly created quantum shot noise detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name, node, f, phase=None):
        Detector.__init__(
            self, name, node, dtype=np.float64, unit="1/sqrt(Hz)", label="ASD"
        )

        self.f = f
        self.phase = phase

    def _get_workspace(self, sims):
        ws = QShot1Workspace(self, sims)
        ws.update_parameter_values()
        return ws


@model_parameter("f1", "Frequency", None, Rebuild.Frequencies)
@model_parameter("f2", "Frequency", None, Rebuild.Frequencies)
@model_parameter("phase1", "Phase", None, Rebuild.NA)
@model_parameter("phase2", "Phase", None, Rebuild.NA)
class QuantumShotNoiseDetectorDemod2(Detector):
    """
    Represents a quantum shot noise detector with 2 RF demodulations.

    It calculates the amplitude spectral density of the photocurrent
    noise of a photodiode output demodulated at the signal frequency,
    considering only vacuum noise contributions (ignoring radiation
    pressure and squeezing effects).

    Parameters
    ----------
    name : str
        Name of newly created quantum shot noise detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name, node, f1, phase1, f2, phase2):
        Detector.__init__(
            self, name, node, dtype=np.float64, unit="1/sqrt(Hz)", label="ASD"
        )

        self.f1 = f1
        self.f2 = f2
        self.phase1 = phase1
        self.phase2 = phase2

    def _get_workspace(self, sims):
        ws = QShotNWorkspace(self, sims, 2)
        ws.update_parameter_values()
        return ws


class GeneralQuantumNoiseDetector(Detector, NoiseDetector):
    """
    Represents a quantum noise detector.

    This detector calculates the amplitude spectral density of the
    photocurrent noise of a DC or demodulated photodiode output.

    Parameters
    ----------
    name : str
        Name of newly created quantum noise detector.

    node : :class:`.Node`
        Node to read output from.

    freqs : list of float or :class:`.Frequency`, optional
        List of mixer demodulation frequencies (in Hz).

    phases : list of float, optional
        List of mixer demodulation phases (in Hz).

    shot_only : bool, optional
        If True, detect only vacuum noise contributions.
    """

    def __init__(self, name, node, freqs=None, phases=None, shot_only=False):
        if freqs is None:
            freqs = []
        if phases is None:
            phases = []

        Detector.__init__(
            self, name, node, dtype=np.float64, unit="1/sqrt(Hz)", label="ASD"
        )
        NoiseDetector.__init__(self, NoiseType.QUANTUM)

        if len(freqs) == 0:
            self.__mode = "dc"
        elif len(phases) == len(freqs):
            self.__mode = "mixer"
        else:
            raise ValueError("'phases' must be as long as 'freqs'.")
        # TODO: Make these private / have getter & setter?
        # for i, f in enumerate(freqs):
        #     if isinstance(f, Frequency):
        #         pass
        #     elif isinstance(f, SourceFrequency):
        #         f = Frequency.from_source(f)
        #     else:
        #         f = SourceFrequency(self.name + "_carrier", f)
        #         f = Frequency.from_source(f)
        #     freqs[i] = f
        self.freqs = np.array(freqs)
        self.phases = np.array(phases)
        self.shot_only = shot_only
        self._request_selection_vector(name)

    def _get_workspace(self, sims):
        ws = QuantumNoiseDetectorWorkspace(self, sims)
        return ws
