"""
The ``detectors`` sub-module contains various non-physical detectors
that can be used to probe to simulation at any point.

Listed below are all the sub-modules within ``detectors`` with brief
descriptions of what is contained in each.
"""

from finesse.detectors.general import Detector, SymbolDetector
from finesse.detectors.amplitude_detector import AmplitudeDetector
from finesse.detectors.bpdetector import BeamProperty, BeamPropertyDetector
from finesse.detectors.camera import CCD, Pixel, ComplexCamera, ScanLine
from finesse.detectors.cavity_detector import CavityProperty, CavityPropertyDetector
from finesse.detectors.gouy import Gouy
from finesse.detectors.knmdetector import KnmDetector
from finesse.detectors.motion_detector import MotionDetector
from finesse.detectors.powerdetector import PowerDetector, CustomPD, SplitPD
from finesse.detectors.quantum_noise_detector import QuantumNoiseDetector


__all__ = (
    "Detector",
    "SymbolDetector",
    "AmplitudeDetector",
    "BeamProperty",
    "BeamPropertyDetector",
    "CCD",
    "Pixel",
    "ComplexCamera",
    "ScanLine",
    "CavityProperty",
    "CavityPropertyDetector",
    "Gouy",
    "KnmDetector",
    "MotionDetector",
    "PowerDetector",
    "CustomPD",
    "SplitPD",
    "QuantumNoiseDetector",
)
