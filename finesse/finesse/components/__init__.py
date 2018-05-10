"""
The ``components`` sub-module contains all the optical components as well as
other objects such as the Frequency.

{autodocs}
"""

from .general import Connector, FrequencyGenerator
from .node import Node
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
        print(autodocs)
        return autodocs

    __doc__ = __doc__.format(autodocs=collect_submodules())