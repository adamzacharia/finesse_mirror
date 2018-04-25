"""
The ``finesse`` module collects the most commonly used classes and functions of
PyFinesse into a single namespace for convenience. Access to the full packages'
components can be obtained through directly importing the relevant sub-modules.

The tables below list the available classes and functions exposed by this module.

{toc}
"""

from finesse.beamtrace import BeamTrace
from finesse.utilities import check_name
from finesse.components import Frequency, Node, Nodes, Connector, Component
from finesse.model import Model

def compile_toc(entries, section_marker='='):
    toc = ''
    for section, objs in entries:
        toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
        toc += '.. autosummary::\n\n'
        for obj in objs:
            toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
    return toc

toc = (
    ('Beam Tracing', (
        BeamTrace,
    )),
    ('Components', (
        Frequency, Node, Nodes, Connector, Component,
    )),
    ('Models', (
        Model,
    )),
    ('Utilities', (
        check_name,
    )),
)

if __doc__:
    __doc__ = __doc__.format(toc=compile_toc(toc))
