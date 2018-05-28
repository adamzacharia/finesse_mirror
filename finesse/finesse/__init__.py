"""
The ``finesse`` module collects the most commonly used classes and functions of
Finesse into a single namespace for convenience. Access to the full packages'
components can be obtained through directly importing the relevant sub-modules.

The tables below list the available classes and functions exposed by this module.

{toc}
"""

# TODO: decide what is to be exposed by "import finesse"
# - below seem fine so far but will want to add more
from .element import ModelElement
from .gaussian import BeamParam
from .model import Model, Simulation

if __doc__:
    def compile_toc(entries, section_marker='='):
        toc = ''
        for section, objs in entries:
            toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
            toc += '.. autosummary::\n\n'
            for obj in objs:
                toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
        return toc

    # TODO: decide which of these, if any, are to be exposed
    # by "import finesse" - remove the ones which aren't from
    # the toc (anything not exposed by this module import should
    # not appear in the toc below)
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
        ('Element of a Model', (
            ModelElement,
        )),
        ('Gaussian Beams',(
            BeamParam,
        )),
        ('Configuration and Simulation Handlers', (
            Model, Simulation,
        )),
        ('Utilities', (
            check_name,
        )),
    )

    __doc__ = __doc__.format(toc=compile_toc(toc))
