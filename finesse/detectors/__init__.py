"""
The ``detectors`` sub-module contains various non-physical detectors
that can be used to probe to simulation at any point.

Listed below are all the sub-modules within ``detectors`` with brief
descriptions of what is contained in each.

.. autosummary::
    :toctree: detectors/
    {contents}

--------

The tables below list the available classes and functions exposed by the ``detectors``
sub-module of the Finesse package.

{toc}
"""

from .general import Detector
from .amplitude_detector import AmplitudeDetector
from .powerdetector import PowerDetector
from .quantum_noise_detector import QuantumNoiseDetector

if __doc__:
    def collect_submodules():
        import os
        import finesse
        autodocs = ''
        submod_list = []
        for file in os.listdir(finesse.__file__.replace('__init__.py', 'detectors/')):
            if file.endswith('.py') and file != '__init__.py':
                submod_list.append(file.split('.')[0])
        # alphabetically sort sub-module list
        submod_list.sort()
        for submod in submod_list:
            autodocs += '\n\tfinesse.detectors.{}'.format(submod)
        return autodocs

    def compile_toc(entries):
        toc = ''
        for section, objs in entries:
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
            PowerDetector,
            QuantumNoiseDetector,
        )),
    )

    __doc__ = __doc__.format(
        contents=collect_submodules(),
        toc=compile_toc(toc),
    )
