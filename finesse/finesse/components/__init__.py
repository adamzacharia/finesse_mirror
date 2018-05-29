"""
The ``components`` module contains all the component type of an interferometer
configuration including the general objects required to connect them and register
node connections.

These include not only optical components such as mirrors and lasers but also electrical
and mechanical component types found in physical interferometers.

The tables below list the available classes and functions exposed by the ``components``
sub-module of the Finesse package.

{toc}
"""

from .general import Connector, FrequencyGenerator
from .node import Node, Nodes
from .space import Space
from .mirror import Mirror
from .beamsplitter import Beamsplitter
from .modulator import Modulator
from .isolator import Isolator
from .laser import Laser
from .nothing import Nothing
from .cavity import Cavity

if __doc__:
    def compile_toc(entries, section_marker='-'):
        toc = ''
        for section, objs in entries:
            #toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
            toc += '\n\n.. rubric:: {}\n\n'.format(section)
            toc += '.. autosummary::\n\n'
            for obj in objs:
                toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
        return toc

    toc = (
        ('Base Components', (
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
        ('Beamsplitters', (
            Beamsplitter,
        )),
        ('Spaces', (
            Space, Nothing,
        )),
        ('Modulators', (
            Modulator,
        )),
        ('Cavities', (
            Cavity,
        ))
    )

    __doc__ = __doc__.format(
        toc=compile_toc(toc)
    )
