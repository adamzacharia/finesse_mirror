Installation
============

For most users we recommend installing the release version of Finesse as this will
always be the most stable. Any bugs found in release versions can be debugged more
easily than in an arbitrary development version, so subsequent minor releases will
typically address these issues faster.

Release version
---------------

*Finesse 3 is still under active development. There is currently no release version available. You
can find the executables for the stable Finesse 2 at* `<http://www.gwoptics.org/finesse>`_.

From source
-----------

Follow the steps below to install the latest state of Finesse 3. Make sure to follow the guide
corresponding to the system you are installing to.

.. rubric:: Linux / MacOS (Unix)

1. If you have not already done so, install the `Conda package manager <https://docs.conda.io/en/latest/miniconda.html>`_.

2. Clone the repository `<https://git.ligo.org/finesse/finesse3>`_ via::

    git clone https://git.ligo.org/finesse/finesse3

3. Change directory to your local copy of the Finesse 3 repository::

    cd finesse3

4. Create a new conda environment using the Finesse 3 environment file::

    conda env create -n <name_of_environment> -f environment.yml

   where you should substitute ``<name_of_environment>`` for a suitable name of your choice, e.g: ``finesse3``.

5. Installation of Finesse 3 in development mode is now simple, just run::

    pip install -e .

   in the root directory of your local copy of the Finesse 3 repository.

.. rubric:: Windows

1. If you have not already done so, install the `Conda package manager <https://docs.conda.io/en/latest/miniconda.html>`_.

2. Clone the repository `<https://git.ligo.org/finesse/finesse3>`_ via::

    git clone https://git.ligo.org/finesse/finesse3

3. Change directory to your local copy of the Finesse 3 repository::

    cd finesse3

4. Create a new conda environment using the Finesse 3 **Windows** environment file::

    conda env create -n <name_of_environment> -f environment_win.yml

   where you should substitute ``<name_of_environment>`` for a suitable name of your choice, e.g: ``finesse3``.

5. To build the Cython extensions of Finesse 3 you must now run::

    python setup.py build_ext --compiler=mingw32 --build-lib .

6. Installation of Finesse 3 in development mode is now simple, just run::

    pip install -e .

   in the root directory of your local copy of the Finesse 3 repository.


If you encounter any issues here then refer to the troubleshooting guide below.


Troubleshooting installation from source on Windows
---------------------------------------------------

A number of different errors may occur when attempting to install Finesse 3 from
source on Windows. The list below should be a comprehensive guide to addressing
these issues.

- I'm getting the following error during the compilation process for the Cython
  extensions: ``cannot find -lmsvcr140``.

Here are the steps to resolve this error::

1. Use the Windows search bar to find a ``vcruntime140.dll`` file. Open the folder
   location of this file and copy it.
2. Paste this file to: ``C:\<ANACONDA_PATH>\envs\<ENV_NAME>\Library\mingw-w64\lib`` where
   ``<ANACONDA_PATH>`` is the path to your conda installation and ``<ENV_NAME>`` is the name
   of your conda environment that you are using for your Finesse 3 installation.
3. If you still get this error after the steps above, then use the Windows search bar
   to find the file ``cygwinccompiler.py``. Open this file and edit the following lines::

    elif int(msc_ver) >= 1900:
        # VS2015 / MSVC 14.0
        # FROM THIS...
        #return ['msvcr140']
        # ... TO THIS
        return ['vcruntime140']
