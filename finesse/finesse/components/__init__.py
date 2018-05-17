"""
The ``components`` sub-module contains all the optical components including
the general objects required to connect them and register node connections.

Listed below are all the sub-modules within ``components`` with brief descriptions
of what is contained in each.

.. toctree::
    :maxdepth: 1

    components/finesse.components.general.rst
    components/finesse.components.node.rst
    components/finesse.components.space.rst
    components/finesse.components.nothing.rst
    components/finesse.components.laser.rst
    components/finesse.components.mirror.rst
    components/finesse.components.modulator.rst

The tables below list the available classes and functions exposed by the ``components``
sub-module of the Finesse package.

{toc}
"""

from .general import Connector, FrequencyGenerator
from .node import Node, Nodes
from .space import Space
from .mirror import Mirror
from .modulator import Modulator
from .laser import Laser
from .nothing import Nothing

if __doc__:
    def collect_submodules():
        import os
        import finesse
        autodocs = ''
        for file in os.listdir(finesse.__file__.replace('__init__.py', 'components/')):
            if file.endswith('.py') and file != '__init__.py':
                file_ext_rmvd = file.split('.')[0]
                autodocs += '.. automodule:: finesse.components.{}\n\t:members:'.format(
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
            FrequencyGenerator, Connector,
        )),
        ('Nodes', (
            Node, Nodes,
        )),
        ('Lasers', (
            Laser,
        )),
        ('Mirrors', (
            Mirror,
        )),
        ('Spaces', (
            Space, Nothing,
        )),
        ('Modulators', (
            Modulator,
        )),
    )

    __doc__ = __doc__.format(
        toc=compile_toc(toc)
    )
    #__doc__ = __doc__.format(autodocs=collect_submodules())