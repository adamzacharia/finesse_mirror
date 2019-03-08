"""
The ``finesse`` module collects the most commonly used classes and functions of
Finesse into a single namespace for convenience. Access to the full packages'
components can be obtained through directly importing the relevant sub-modules which
are listed in the table below.

.. autosummary::
    {contents}

--------

The sections below detail the available classes and functions exposed by this module.

{toc}
"""

# TODO: decide what is to be exposed by "import finesse"
# - below seem fine so far but will want to add more
from .element import ModelElement
from .gaussian import BeamParam
from .model import Model
from .simulation import Simulation
from datetime import datetime 
import pkg_resources 

setup_version=pkg_resources.get_distribution("finesse").version
[version, githash] = setup_version.split('+')
num_spaces = 33 - len(version) - len(githash)
print("""------------------------------------------------------------------------
                     FINESSE {} {} (build {})
       o_.-=.        Frequency domain INterferomEter Simulation SoftwarE
      (\\'\".\\|                           http://www.gwoptics.org/finesse/
      .>' (_--.      
   _=/d   ,^\\       
  ~~ \\)-'   '       
     / |             
    '  '                                         {}
------------------------------------------------------------------------""".format(
    version, ' '*num_spaces, githash, datetime.now().strftime("%d %B %Y, %H:%M:%S")))
    
if __doc__:
    def collect_submodules():
        import os
        #import finesse
        autodocs = ''
        submod_list = []
        for file in os.listdir(__file__.replace('__init__.py', '')):
            if file.endswith('.py') and file != '__init__.py':
                submod_list.append(file.split('.')[0])
            elif not '.' in file and file != 'SuiteSparse' and file != '__pycache__':
                if '__init__.py' in os.listdir(__file__.replace('__init__.py', file+'/')):
                    submod_list.append(file)
        # alphabetically sort sub-module list
        submod_list.sort()
        for submod in submod_list:
            autodocs += '\n\tfinesse.{}'.format(submod)
        return autodocs

    def compile_toc(entries):
        toc = ''
        for section, objs in entries:
            toc += '\n\n.. rubric:: {}\n\n'.format(section)
            #toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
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
        ('Gaussian Beams', (
            BeamParam,
        )),
        ('Configuration and Simulation Handlers', (
            Model, Simulation,
        )),
        ('Utilities', (
            check_name,
        )),
    )

    __doc__ = __doc__.format(
        contents=collect_submodules(),
        toc=compile_toc(toc)
    )
