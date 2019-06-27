"""
Fast C functions for common mathematical routines
used across all the various Cython extensions of Finesse.

.. autosummary::
    :toctree: cmath/
    {contents}
"""

if __doc__:
    def collect_submodules():
        import os
        import finesse
        autodocs = ''
        submod_list = []
        for file in os.listdir(finesse.__file__.replace('__init__.py', 'cmath/')):
            if file.endswith(".pyx") or (file.endswith('.py') and file != '__init__.py'):
                submod_list.append(file.split('.')[0])
        # alphabetically sort sub-module list
        submod_list.sort()
        for submod in submod_list:
            autodocs += '\n\tfinesse.cmath.{}'.format(submod)
        return autodocs

    __doc__ = __doc__.format(contents=collect_submodules())
