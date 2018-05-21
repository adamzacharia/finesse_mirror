"""
The :mod:`finesse.detectors` sub-module contains various non-physical detectors
that can be used to probe to simulation at any point.

{toc}
"""

from .general import Detector
from .amplitude_detector import AmplitudeDetector
from .photodetector import Photodetector

if __doc__:
    def collect_submodules():
        import os
        import finesse
        autodocs = ''
        for file in os.listdir(finesse.__file__.replace('__init__.py', 'detectors/')):
            if file.endswith('.py') and file != '__init__.py':
                file_ext_rmvd = file.split('.')[0]
                autodocs += '.. automodule:: finesse.detectors.{}\n\t:members:'.format(
                    file_ext_rmvd
                )
                autodocs += '\n\n'
        return autodocs

    def compile_toc(entries, section_marker='='):
        toc = ''
        for section, objs in entries:
            toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
            toc += '.. autosummary::\n\n'

            for obj in objs:
                toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
        return toc

    toc = (
        ('General Components', (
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
