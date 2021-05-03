.. include:: /defs.hrst

.. _requirements_guide:

=================================
Adding and modifying dependencies
=================================

|Finesse| makes use of various other software and libraries to build, test and run.
These are mainly Python dependencies, i.e. other Python libraries that |Finesse| imports
at run or test time, but a few are system dependencies: software that must exist on the
platform that builds and/or runs Finesse, not necessarily Python-based. The procedure
for adding, modifying and removing dependencies varies depending on where in the
software stack the dependency sits. This page describes the instructions for each case.

.. note::

    Normally end users should not need to worry about installing dependencies
    themselves, since the plan for |Finesse| is to build and distribute packages that
    bundle and/or automate the installation of such dependencies (bdist wheels for Linux
    and OSX, and conda packages for Windows); however, these dependencies are required
    in order to build *those* wheels/packages (by the continuous integration pipeline,
    for example).

Python package dependencies
===========================

The Python dependencies for |Finesse| are defined in `pip <https://pip.pypa.io//>`_
``requirements`` files. These files are platform independent.

There are four ``pip`` requirements files in total, used in various situations:

- `requirements.txt
  <https://git.ligo.org/finesse/finesse3/-/blob/master/requirements.txt>`_ --- core
  packages needed to run |Finesse|.
- `requirements-build.txt
  <https://git.ligo.org/finesse/finesse3/-/blob/master/requirements-build.txt>`_ ---
  packages required to build |Finesse| C extensions.
- `requirements-doc.txt
  <https://git.ligo.org/finesse/finesse3/-/blob/master/requirements-doc.txt>`_ ---
  packages required to build the documentation.
- `requirements-test.txt
  <https://git.ligo.org/finesse/finesse3/-/blob/master/requirements-test.txt>`_ ---
  packages required to run the |Finesse| test suite.
- `requirements-dev.txt
  <https://git.ligo.org/finesse/finesse3/-/blob/master/requirements-dev.txt>`_ --- all
  of the above plus some extra formatting and version control related packages for
  working with |Finesse| source code.

In addition to the above requirements files, |Finesse| uses separate
``install_requires`` and ``extras_require`` keyword arguments in ``setup.py``. This is
based on following the best practices recommended in the `Python packaging guides
<https://packaging.python.org/discussions/install-requires-vs-requirements/>`_.

Adding a package to the requirements
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The process outlined below should be adhered to when adding a package to any of the
Python requirements categories.

1. Identify the package needed and consider why it is needed in addition to the current
   requirements. If it is a large package or involves many source code changes to
   accommodate it, then submit an issue to the `Issue Tracker
   <https://git.ligo.org/finesse/finesse3/issues>`_ before continuing.

2. Determine the minimum / maximum version of the package required to run the code that
   you are adding / changing. You should verify that tests pass with the additional
   package on your local machine - see :ref:`testing`.

3. Ascertain the category that the requirement falls under - i.e. if it is a package
   needed for a new documentation feature then it should be added to the
   ``requirements-doc.txt`` file.

4. Add the package name *and pinned version* to the relevant requirements file. For
   example, if the package is called ``foo`` and the version you want people to use is
   ``v1.1.0`` then add the line::

    foo == 1.1.0

   to the associated requirements file.

5. Add the package name *without the pinned version* to

   a. the ``REQUIRES`` list in ``setup.py`` if it is a core package required to run
      |Finesse| OR
   b. the ``EXTRAS`` dict in ``setup.py`` if it is any other type of package.

Changing the pinned version of a dependency
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Follow the process below to modify the version of an existing requirement.

1. Identify the package version to modify and consider why you need to change the
   required version. If it is a core package used frequently (e.g. ``NumPy``) then
   submit an issue to the `Issue Tracker
   <https://git.ligo.org/finesse/finesse3/issues>`_ before continuing.

2. Determine the version you want to change the requirement to. This can be a minimum
   version, maximum version or pinned at some specific version number.

3. Find the package name in the correct requirements file and modify the version number
   and condition to the value determined from the previous step.  For example, if the
   package is called ``foo`` and the current pinned version is ``v1.1.0`` then the line
   in the requirements file will be::

    foo == 1.1.0

   If you want to change this to a minimum version of ``v1.3.0`` then this line should
   be changed to::

    foo >= 1.3.0

5. Verify that the test suites pass with the package version changed on your local
   machine - see :ref:`testing` - before attempting to merge the changes.

Removing a required package
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Occasionally, we may want to remove a package from the requirements if it is no longer
used (typically when a better solution to some problem has been found using a new /
existing package). In this case, the process outlined here should be followed for
removing the package.

1. Identify the package to remove and consider why it should be removed. If it is a
   large package or involves many source code changes to accommodate it, then submit an
   issue to the `Issue Tracker <https://git.ligo.org/finesse/finesse3/issues>`_ before
   continuing.

2. Ascertain the category that the requirement falls under - i.e. if it was a package
   needed for a feature of |Finesse| itself then it should be removed from the
   ``requirements.txt`` file.

3. Remove the line containing the package name from the relevant requirements file.

4. Delete the line containing the package name from

   a. the ``REQUIRES`` list in ``setup.py`` if it is a core package required to run
      |Finesse| OR
   b. the ``EXTRAS`` dict in ``setup.py`` if it is any other type of package.

5. Verify that the test suites pass with the package removed from your local machine -
   see :ref:`testing` - before attempting to merge the changes.

Upstream dependencies
=====================

Some dependencies are required in order to build |Finesse| on various platforms.
Building takes place on the project's GitLab continuous integration (CI) pipeline. Since
upstream dependencies don't change very often, some of the pipeline jobs run using
prepared Docker images with the dependencies pre-installed. Others use conda environment
files. These are explained below.

Docker
~~~~~~

The Docker images defining upstream dependencies for various CI jobs are hosted on the
`GitLab container registry <https://git.ligo.org/finesse/docker/container_registry>`__.
Changing upstream dependencies therefore usually requires changing and rebuilding the
Docker definition files hosted in the `Finesse Docker repository
<https://git.ligo.org/finesse/docker/>`__.

To add or modify a dependency for a Docker image, edit the relevant ``Dockerfile``.
This typically involves using each image's relevant package manager, usually ``apt`` or
``yum``.

Changes pushed to the Finesse Docker repository will trigger a rebuild of the Docker
images used by the |Finesse| repository's pipeline.

Conda
~~~~~

Conda dependencies are defined in ``environment.yml`` for Linux/OSX and
``environment-win.yml`` for Windows, both in the |Finesse| repository root directory.

.. todo::

   Document procedure for adding Conda dependencies.
