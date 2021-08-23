.. include:: ../../../defs.hrst
.. _source-installation:

Installing from source
======================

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

    The following descriptions may not include any activation of particular
    Python environment that |Finesse| will be installed into. We assume
    if you are installing from source you will be activating a Python
    environment of your own choosing and you know how to do this. If you
    do not, we recommend using virtualenv or Conda which are linked below.

    `pip and virtualenv <https://packaging.python.org/guides/installing-using-pip-and-virtual-environments/>`__

    `Conda environments <https://conda.io/projects/conda/en/latest/user-guide/tasks/manage-environments.html>`__

.. toctree::

    windows
    mac
    linux

.. _source-rebuild:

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

.. _source-change-version:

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
