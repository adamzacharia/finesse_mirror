"""
The ``components`` module contains all the component type of an interferometer
configuration including the general objects required to connect them and register
node connections.

These include not only optical components such as mirrors and lasers but also electrical
and mechanical component types found in physical interferometers.

Listed below are all the sub-modules of the ``components`` module with
a brief description of the contents of each.

.. autosummary::
    :toctree: components/
    {contents}

--------

The tables below list the available classes and functions exposed by the ``components``
sub-module of the Finesse package.

{toc}
"""

from .general import Connector, FrequencyGenerator, Surface
from .node import Node, NodeType, NodeDirection, Port
from .beamsplitter import Beamsplitter
from .cavity import Cavity
from .isolator import Isolator
from .laser import Laser
from .lens import Lens
from .mirror import Mirror
from .modulator import Modulator
from .nothing import Nothing
from .photodiode import Photodiode
from .signal import SignalGenerator
from .space import Space
from .wire import Wire
from .electronics import FilterZPK
from .mechanical import PZT, Joint
    
if __doc__:
    def collect_submodules():
        import os
        import finesse
        autodocs = ''
        submod_list = []
        for file in os.listdir(finesse.__file__.replace('__init__.py', 'components/')):
            if file.endswith('.py') and file != '__init__.py':
                submod_list.append(file.split('.')[0])
        # alphabetically sort sub-module list
        submod_list.sort()
        for submod in submod_list:
            autodocs += '\n\tfinesse.components.{}'.format(submod)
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
        ('Base Components', (
            Connector, FrequencyGenerator,
        )),
        ('Beamsplitters', (
            Beamsplitter,
        )),
        ('Cavities', (
            Cavity,
        )),
        ('Isolators', (
            Isolator,
        )),
        ('Lasers', (
            Laser,
        )),
        ('Lenses', (
            Lens,
        )),
        ('Mirrors', (
            Mirror,
        )),
        ('Modulators', (
            Modulator,
        )),
        ('Photodiodes', (
            Photodiode,
        )),
        ('Ports and Nodes', (
            Port, Node,
        )),
        ('Signals', (
            SignalGenerator,
        )),
        ('Spaces', (
            Space, Nothing,
        )),
        ('Wires', (
            Wire,
        )),
    )

    __doc__ = __doc__.format(
        contents=collect_submodules(),
        toc=compile_toc(toc)
    )
