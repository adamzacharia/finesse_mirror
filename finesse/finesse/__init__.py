"""
The ``finesse`` module collects the most commonly used classes and functions of
Finesse into a single namespace for convenience. Access to the full packages'
components can be obtained through directly importing the relevant sub-modules.

The tables below list the available classes and functions exposed by this module.

{toc}
"""

from .element import ModelElement
from .model import Model, Simulation
from .gaussian import BeamParam

if __doc__:
    def compile_toc(entries, section_marker='='):
        toc = ''
        for section, objs in entries:
            toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
            toc += '.. autosummary::\n\n'
            for obj in objs:
                toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
        return toc


    from finesse.beamtrace import BeamTrace
    from finesse.utilities import check_name
    from finesse.components import Node, Connector

    toc = (
        ('Beam Tracing', (
            BeamTrace,
        )),
        ('Components', (
            Node, Connector,
        )),
        ('Gaussian Beams',(
            BeamParam,
        )),
        ('Models', (
            Model, Simulation,
        )),
        ('Utilities', (
            check_name,
        )),
    )

    __doc__ = __doc__.format(toc=compile_toc(toc))
