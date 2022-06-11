.. include:: ../../defs.hrst
.. _installation-pypi:

From PyPI (with e.g. pip)
-------------------------

.. warning::

    The `current version <https://pypi.org/project/finesse/>`__ of |Finesse| hosted on
    PyPi is a pre-release which is still under heavy development. This means extra care
    is required in both installing it and interpreting its results. In particular, the
    current package is a `source distribution
    <https://medium.com/ochrona/understanding-python-package-distribution-types-25d53308a9a>`__
    which means you must already have the :ref:`build requirements <requirements_guide>`
    installed. If you wish to preview |Finesse| without managing the build requirements
    yourself, install the :ref:`conda package <installation-conda>` instead.

When installing using `pip` this approach, it is recommended to install |Finesse| in a
virtual environment. This ensures that dependencies required for |Finesse| to run do not
conflict with other packages installed on your computer.

.. seealso::

    For more information on virtual environments, see the `Virtual Environments and
    Packages <https://docs.python.org/3/tutorial/venv.html>`__ section of the Python
    documentation.

|Finesse| is available on PyPI with the package name ``finesse``. There are many package
managers available for Python but the most common is `pip
<https://pip.pypa.io/en/stable/installing/>`__. Instructions for setting up a virtual
environment and installing |Finesse| via pip are given for each supported platform
below.

Linux / macOS
~~~~~~~~~~~~~

|Finesse| is not a pure python package needs to be compiled. Currently there are no
compiled binaries uploaded to Pypi. Before installing on Linux or MacOS you need to
install some system dependencies. If you do not have administrator rights or do not
want to install system packages then please install finesse using Conda.

On Linux systems you need to have installed the Suitesparse libraries.

.. code-block:: console

    $ apt install libsuitesparse-dev # On Debian based systems
    $ yum install suitesparse # On Redhat based systems

On MacOS you will need to install Suitesparse and the OpenMP libraries. These can be
installed using the third party package managers `Homebrew <https://brew.sh/>`__
or `MacPorts <https://www.macports.org/>`__.

.. code-block:: console

    $ brew install suitesparse libomp

To create a virtual environment, open up a terminal and run:

.. code-block:: console

    $ python -m venv finesse

Activate the virtual environment in your current terminal using:

.. code-block:: console

    $ source finesse/bin/activate

You should now see ``(finesse)`` before the prompt symbol in your console. Finally
install |Finesse| using your favourite Python package manager, e.g. pip, with:

.. code-block:: console

    (finesse) $ pip install finesse

You can quickly verify Finesse is installed correctly by running:

.. code-block:: console

    (finesse) $ kat3 --version

If it lists the Finesse version, everything should be set up.

Windows
~~~~~~~

To create a virtual environment, open up a command prompt or powershell terminal and
run:

.. code-block:: doscon

    C:\> py -m venv finesse

Activate the virtual environment in your current prompt using:

.. code-block:: doscon

    C:\> finesse\Scripts\activate.bat

You should now see ``(finesse)`` before the prompt symbol in your console. Finally
install |Finesse| using pip with:

.. code-block:: doscon

    (finesse) C:\> pip install finesse

You can quickly verify |Finesse| is installed correctly by running:

.. code-block:: doscon

    (finesse) C:\> kat3 --version

If it lists the |Finesse| version, everything should be set up.
