"""
Useful common utility functions and classes used throughout the
Finesse package.
"""

# TODO: sort out which things get imported at the module level here
from .components import attached_refractive_indices
from .units import SI, SI_LABEL, SI_VALUE
from .misc import check_name, pairwise

if __doc__:
    def collect_submodules():
        import os
        import finesse
        autodocs = ''
        submod_list = []
        for file in os.listdir(finesse.__file__.replace('__init__.py', 'utilities/')):
            if file.endswith('.py') and file != '__init__.py':
                submod_list.append(file.split('.')[0])
        # alphabetically sort sub-module list
        submod_list.sort()
        for submod in submod_list:
            autodocs += '\n\tfinesse.utilities.{}'.format(submod)
        return autodocs

    __doc__ = __doc__.format(contents=collect_submodules())
