"""
The ``detectors`` sub-module contains various non-physical detectors
that can be used to probe to simulation at any point.

The tables below list the available classes and functions exposed by the ``detectors``
sub-module of the Finesse package.

{toc}
"""

from .general import Detector
from .amplitude_detector import AmplitudeDetector
from .photodetector import Photodetector

if __doc__:
    def compile_toc(entries, section_marker='='):
        toc = ''
        for section, objs in entries:
            #toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
            toc += '\n\n.. rubric:: {}\n\n'.format(section)
            toc += '.. autosummary::\n\n'
            for obj in objs:
                toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
        return toc

    toc = (
        ('General Detectors', (
            Detector,
        )),
        ('Detectors', (
            AmplitudeDetector,
            Photodetector,
        )),
    )

    __doc__ = __doc__.format(
        toc=compile_toc(toc),
    )
