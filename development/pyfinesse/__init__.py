"""
The ``pyfinesse`` module collects the most commonly used classes and functions of
PyFinesse into a single namespace for convenience. Access to the full packages'
components can be obtained through directly importing the relevant sub-modules.

The tables below list the available classes and functions exposed by this module.

{toc}
"""

from pyfinesse.beamtrace import BeamTrace
from pyfinesse.utilities import check_name
#from pyfinesse.components import Frequency, Node, Nodes, Connector, Component
#from pyfinesse.model import Model

def compile_toc(entries, section_marker='='):
    toc = ''
    for section, objs in entries:
        toc += '\n\n%s\n%s\n\n' % (section, section_marker * len(section))
        toc += '.. autosummary::\n\n'
        for obj in objs:
            toc += '    ~%s.%s\n' % (obj.__module__, obj.__name__)
    return toc

toc = (
    ('Beam Tracing', (
        BeamTrace,
    )),
    ('Utilities', (
        check_name,
    )),
    #('Components', (
    #    Frequency, Node, Nodes, Connector, Component
    #)),
    #('Models', (
    #    Model
    #))
)

if __doc__:
    __doc__ = __doc__.format(toc=compile_toc(toc))
