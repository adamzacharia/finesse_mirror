.. include:: ../defs.hrst
.. _installation:


Installation
============

The recommended way to install |Finesse| is to use the Conda package. This handles the
installation of the system and Python requirements in order to run |Finesse|, and is
available on most platforms.

Alternatively, depending on your system, there may be a pre-built package available to
install from `PyPI <https://pypi.org/project/finesse/>`__ using your favorite Python
package manager.


Via PyPI, `pip`
---------------

When installing using `pip` this approach, it is recommended to install |Finesse| in a virtual environment.
This ensures that dependencies required for |Finesse| to run do not conflict with other
packages installed on your computer.

.. seealso::

    For more information on virtual environments, see the `Virtual Environments and
    Packages <https://docs.python.org/3/tutorial/venv.html>`__ section of the Python
    documentation.

|Finesse| is available on PyPI with the package name ``finesse``. There are many package
managers available for Python but the most common is `pip
<https://pip.pypa.io/en/stable/installing/>`__. Instructions for setting up a virtual
environment and installing |Finesse| via pip are given for each supported platform
below.

Linux / Mac OSX
~~~~~~~~~~~~~~~

To create a virtual environment, open up a terminal and run:

.. code-block:: console

    $ python -m venv finesse

Activate the virtual environment in your current terminal using:

.. code-block:: console

    $ source finesse/bin/activate

Install |Finesse| via pip with:

.. code-block:: console

    (finesse) $ pip install finesse

Windows
~~~~~~~

To create a virtual environment, open up a DOS command prompt and run:

.. code:: doscon

    C:\> py -m venv finesse

Activate the virtual environment in your current command prompt using:

.. code-block:: doscon

    C:\> finesse\Scripts\activate.bat

Install |Finesse| via pip with:

.. code-block:: doscon

    (finesse) C:\> pip install finesse


Via Conda
---------

.. todo:: Document installing Finesse Conda package once available

.. todo:: Note on using Conda Forge


Via Source
----------

Installing |Finesse| from source means you can get access to mulitple versions,
including the latest development features. This method should only be used by
people who either want to run latest release or want to make changes to the
way |Finesse| runs. Regular uses should try and use the above methods for installing
|Finesse| before using this method.

If you are planning on making changes to |Finesse| please read the developer
documentation.

The |Finesse| source code is managed using the versioning control software `git
<https://git-scm.com/>`__.

It's difficult to provide build instructions for all possible systems and configurations.
Below we detail the most common ways we know of or use ourselves as developers
for building |Finesse|. If you run into issues please contact us.

.. warning::

    The following commands descriptions do not include any activation of the
    Python environment that |Finesse| will be installed into. We assume
    if you are installing from source you will be activating a Python
    environment of your own choosing and you know how to do this. If you
    do not, we recommend using virtualenv or Conda which are linked below.

    `pip and virtualenv <https://packaging.python.org/guides/installing-using-pip-and-virtual-environments/>`__

    `Conda environments <https://conda.io/projects/conda/en/latest/user-guide/tasks/manage-environments.html>`__

Mac OSX
~~~~~~~

When installing from OSX you'll need to ensure you have xcode and its command line utilities installed.
Xcode can be installed from the app store. Once that is installed open a terminal and install
the command line utilities:

.. code-block:: console

    xcode-select --install

Use `MacPorts <https://www.macports.org/>`__ or `Brew <https://brew.sh/>`__ to install
the `suitesparse <https://people.engr.tamu.edu/davis/suitesparse.html>`__ library.
Alternatively you can also get it using `Conda <https://anaconda.org/anaconda/suitesparse>`__
if you are using that anyway for environment or package managing.

.. code-block:: console

    git clone https://git.ligo.org/finesse/finesse3.git
    cd finesse3
    git checkout develop # use this for the latest development release, omit if not
    pip install -e .
    python -c 'import finesse; print(finesse.__version__)'

Known problems
##############

OSX Catalina can sometimes thrown an error that it cannot find stdio.h. This appears to be a
path setup issue. It can be fixed using

.. code-block:: console

    export CPATH='/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include:/opt/local/include'
    export LIBRARY_PATH='/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib:/opt/local/lib'




Windows
~~~~~~~

.. todo:: Add details for Windows

Linux
~~~~~

.. todo:: add other linux distros

Debian based systems need the packages:

.. code-block:: console

    apt install make gcc python3 python3-pip git libsuitesparse-dev




Once the relevant system packages are installed simply clone the
repository and build |Finesse|.

.. code-block:: console

    git clone https://git.ligo.org/finesse/finesse3.git
    cd finesse3
    git checkout develop # use this for the latest development release, omit if not
    pip3 install -e .
    python3 -c 'import finesse; print(finesse.__version__)'

Installing |Finesse| can take some time as it needs to compile many Cython
files before it can run. You should see no errors and the version
number installed should be printed


Rebuilding |Finesse| after downloading source
---------------------------------------------

Once you have installed |Finesse| from source you can easily get updates
and rebuild it.

.. code-block:: console

    cd finesse3
    git pull
    make realclean # clears all previous build objects
    make

This should re-make |Finesse| from a clean start and can take some time.
For small changes to the source you can omit `make realclean`.


Changing |Finesse| versions after downloading source
-----------------------------------------------------

Switching versions in |Finesse| involves checking out
a different git branch or commit id. The process is similar to above
when rebuilding, except you use `git checkout` before building.
It is always recommended to use `make realclean` when switching
branches or commits

.. code-block:: console

    cd finesse3
    git checkout [version] # see below for options
    git pull
    make realclean # clears all previous build objects
    make

Common versions used:
    * `git checkout master` : latest stable release
    * `git checkout develop` : latest development release (not necesarily stable or runnable)
    * `git checkout 3.0a1` : a particular version number
