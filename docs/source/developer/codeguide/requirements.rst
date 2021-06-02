.. include:: /defs.hrst

.. _requirements_guide:

Requirements for building, running and developing Finesse
=========================================================

**Source code:** :source:`setup.py </setup.py>`, :source:`setup.cfg </setup.cfg>`,
:source:`pyproject.toml </pyproject.toml>`

|Finesse|'s Python dependencies are specified following the approach defined by
:pep:`517`. This allows for dependencies to be listed in a build system independent way,
allowing users to use different frontends (such as `pip
<https://pip.pypa.io/en/stable/>`__ or `poetry <https://python-poetry.org/>`__) without
requiring changes to the |Finesse| configuration.

:pep:`517` specifies that *build* dependencies are defined in :source:`pyproject.toml
</pyproject.toml>` and *runtime* and *extra* dependencies are defined in
:source:`setup.cfg </setup.cfg>` and/or :source:`setup.py </setup.py>`. This way, build
dependencies are kept separate and are known without having to execute any Python code,
which makes it possible to build projects in isolation and prevents a few error classes
(see :pep:`the PEP description <517>` for more information). It's not strictly necessary
to use *both* :source:`setup.cfg </setup.cfg>` and/or :source:`setup.py </setup.py>` for
specifying runtime and extra dependencies; it's recommended to use the declarative
:source:`setup.cfg </setup.cfg>` if possible. In |Finesse|, however, the need to build
Cython extensions requires some special logic that is not easily implemented in
:source:`setup.cfg </setup.cfg>` and is therefore instead defined in :source:`setup.py
</setup.py>`.

Settings for various development tools can also often be stored in their own sections in
:source:`setup.cfg </setup.cfg>` or :source:`pyproject.toml </pyproject.toml>`. For
|Finesse| it is preferable to use :source:`pyproject.toml </pyproject.toml>` for such
settings, but not all tools support it (e.g. ``flake8``) so some settings are stored
also in the former.

In addition to Python dependencies, |Finesse| requires some system dependencies in order
to be built. These are not required for end users using an appropriate wheel. These are
independent of Python and are therefore not specified in :source:`setup.cfg
</setup.cfg>`.

.. note::

   :pep:`517` recommends (but does not strictly require) that build tools build projects
   in isolation. This means that build dependencies (see below) are installed in a
   temporary location, used only for the building of the package, then deleted when the
   built package is installed in the user's environment. This is usually beneficial
   because it means build dependencies (such as Cython) don't need to be available in
   the local environment, but when debugging build issues it may be useful to switch
   this behaviour off. In ``pip`` this can be done with the ``--no-build-isolation``
   flag when running ``pip install``.

Modifying dependencies
----------------------

Runtime dependencies, i.e. those required for running |Finesse| on a user's computer,
are listed in the ``install_requires`` key of the ``[options]`` section of
:source:`setup.cfg </setup.cfg>`. As |Finesse| is widely used on many different
platforms, runtime dependencies should in general be minimised to mitigate the risk of
`resolution issues <https://en.wikipedia.org/wiki/Dependency_hell>`__, and, where
unavoidable, should ideally favour popular, widely used packages.

It's important for runtime dependencies to be **pinned**, i.e. set to specific or
narrowly defined ranges of versions. This reduces the risk that updates to dependencies
break released versions of |Finesse|; this way, if the release is sufficiently well
tested at release time, it should stay "working" for as long as its pinned dependencies
are still available.

Other project dependencies are required only for building |Finesse| into packages for
distribution to users and to assist with the development:

- *Build* dependencies are defined in the ``requires`` key within the ``[build-system]``
  section of :source:`pyproject.toml </pyproject.toml>`.
- *Extra* dependencies are defined in the ``[options.extras_require]`` section of
  :source:`setup.cfg </setup.cfg>`. Listed here are keys and values representing groups
  of extra dependencies of a certain topic. For example, the key ``docs`` lists
  dependencies required for building the documentation.

Adding a new required package
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The process outlined below should be adhered to when adding a package to any of the
requirements categories.

1. Identify the package needed and consider why it is needed in addition to the current
   requirements. If it is a large package or involves many source code changes to
   accommodate it, then submit an issue to the `Issue Tracker
   <https://git.ligo.org/finesse/finesse3/issues>`_ before continuing.

2. Determine the minimum / maximum version of the package required to run the code that
   you are adding / changing. You should verify that tests pass with the additional
   package on your local machine - see :ref:`testing`.

3. Ascertain the category that the requirement falls under and the location that the
   requirement must therefore be listed - i.e. if it is a package needed for a new
   documentation feature then it should be added to the ``[options.extras_require]``
   section of :source:`setup.cfg </setup.cfg>`.

4. Add the package name (*and pinned version(s)*, if it's a runtime dependency) to the
   relevant requirements file. The format is defined by :pep:`508`. For example, if the
   package is called ``foo`` and the version you want people to use is ``v1.1.0`` then
   add the line::

    foo == 1.1.0

   to the associated file.

Changing the version of a requirement
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

It's generally good to make use of the latest versions of dependencies to benefit from
new features and bug fixes, as long as they are compatible with |Finesse|. This of
course only applies to pinned dependencies.

1. Follow the steps in the section above for adding new dependencies, but instead find
   and modify the version of the existing dependency in the respective file.

2. Verify that the :ref:`test suites <testing>` pass with the package version changed on
   your local machine before attempting to merge the changes.

Removing a requirement
~~~~~~~~~~~~~~~~~~~~~~

Occasionally, we may want to remove a package from the requirements if it is no longer
used (typically when a better solution to some problem has been found using a new /
existing package). In this case, the process outlined here should be followed for
removing the package.

1. Follow the steps in the section above for adding new dependencies, but instead find
   and delete the dependency in the respective file.

2. Verify that the :ref:`test suites <testing>` pass with the package version changed on
   your local machine before attempting to merge the changes.
