"""
Tools for tracing Gaussian beams through a Finesse :class:`.Model`
instance.

Listed below are all the sub-modules of the ``components`` module with
a brief description of the contents of each.

.. autosummary::
    :toctree: tracing/
    {contents}
"""

from .beamtrace import BeamTrace
from .tracer import Tracer, TraceType
from .tracerout import TracerOut, TraceDataEntry

if __doc__:
    def collect_submodules():
        import os
        import finesse
        autodocs = ''
        submod_list = []
        for file in os.listdir(finesse.__file__.replace('__init__.py', 'tracing/')):
            if file.endswith('.py') and file != '__init__.py':
                submod_list.append(file.split('.')[0])
        # alphabetically sort sub-module list
        submod_list.sort()
        for submod in submod_list:
            autodocs += '\n\tfinesse.tracing.{}'.format(submod)
        return autodocs

    __doc__ = __doc__.format(contents=collect_submodules())
