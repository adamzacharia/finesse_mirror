import pkg_resources 
import sys
import datetime
import textwrap

def kat():
    """
    Commandline function that should replicate Finesse v2 `kat` command, so take some .kat file
    run it, and save the output file.
    """
    setup_version=pkg_resources.get_distribution("finesse").version
    [version, githash] = setup_version.split('+')
    num_spaces = 33 - len(version) - len(githash)
    print(
    """------------------------------------------------------------------------
                   FINESSE {} {} (build {})
     o_.-=.        Frequency domain INterferomEter Simulation SoftwarE
    (\\'\".\\|                           http://www.gwoptics.org/finesse/
    .>' (_--.      
  _=/d   ,^\\       
  ~~ \\)-'   '       
   / |             
  '  '                                         {}
------------------------------------------------------------------------""".format(
        version, ' '*num_spaces, githash, datetime.datetime.now().strftime("%d %B %Y, %H:%M:%S")))  