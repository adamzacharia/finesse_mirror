.. include:: /defs.hrst

.. _requirements_guide:

Requirements for building, running and developing Finesse
=========================================================

|Finesse| requires Python 3.8 or higher. Python 3.8 is a hard requirement due to the use
of positional-only arguments, walrus operators, the use of
:class:`functools.singledispatchmethod` and the requirement for ``dict`` to be
reversible in the code.

|Finesse| additionally requires one system dependency:

- SuiteSparse 4.0 or higher

SuiteSparse is only required to build |Finesse|, not to run it. That means users using a
built |Finesse| distribution (e.g. a Conda package or bdist wheel) do not need to
install it manually, but if someone tries to install a source distribution they will.

Python requirements
-------------------

**Source code:** :source:`setup.py </setup.py>`, :source:`setup.cfg </setup.cfg>`,
:source:`pyproject.toml </pyproject.toml>`

|Finesse|'s Python dependencies are specified following the approach defined by
:pep:`517`. This allows for dependencies to be listed in a build system independent way,
allowing users to use different frontends (such as `pip
<https://pip.pypa.io/en/stable/>`__ or `poetry <https://python-poetry.org/>`__) without
requiring changes to the |Finesse| project.

PEP 517 specifies that *build* dependencies are defined in ``pyproject.toml`` and
*runtime* and *extra* dependencies are defined in ``setup.cfg`` and/or ``setup.py``.
It's not strictly necessary to use *both* ``setup.cfg`` and/or ``setup.py`` for
specifying runtime and extra dependencies; it's recommended to use only the declarative
``setup.cfg`` if possible. In |Finesse|, however, the need to build Cython extensions
requires some special logic that is not easily implemented in ``setup.cfg`` and is
therefore instead defined in ``setup.py``. Build tools merge the information provided by
both files to figure out what to do.

.. note::

   PEP 517 recommends (but does not strictly require) that build tools build projects in
   isolation by default. This means that build dependencies are installed in a temporary
   location, used only for the building of the package, then deleted when the built
   package is installed in the user's environment. This is usually beneficial because it
   helps to catch missing dependencies and removes the need for build dependencies (such
   as ``Cython``) to be available in the local environment, but when debugging build
   issues it can be useful to switch this behaviour off. In pip this can be done by
   adding the ``--no-build-isolation`` flag to ``pip install``. Note that you'll need to
   ensure the ``inplacebuild`` extras listed in ``pyproject.toml`` are installed.

Version pinning
~~~~~~~~~~~~~~~

The versions of the |Finesse| runtime requirements are set by a compromise between the
desire to use the latest (and usually greatest) versions and the need to help package
managers include |Finesse| alongside other tools with their own, possibly conflicting,
requirements. It is therefore best to set only minimum required versions in
``setup.cfg``, leaving the maximum version open unless there are incompatibilities.

We rely on the regular running of the tests in the continuous integration pipeline to
catch issues created by the latest versions of dependencies. In cases where a particular
dependency version is identified to cause problems with |Finesse|, it can be forbidden
in the version string for the respective dependency in ``setup.cfg`` (see next section).
It is also useful to leave a note next to the requirement to inform others (including
package maintainers, who may not be |Finesse| developers) why this is the case.

.. note::

   As described above, the *building* of |Finesse| usually takes place in an isolated
   environment, so these can be pinned in ``pyproject.toml`` to whatever versions we
   like without causing trouble integrating |Finesse| into various package repositories.

Modifying requirements
~~~~~~~~~~~~~~~~~~~~~~

Runtime dependencies, i.e. those required for running |Finesse| on a user's computer,
are listed in the ``install_requires`` key of the ``[options]`` section of
``setup.cfg``.

Other project dependencies are required only for building |Finesse| into packages for
distribution to users and to assist with the development:

- *Build* dependencies are defined in the ``requires`` key within the ``[build-system]``
  section of ``pyproject.toml``.
- *Extra* dependencies are defined in the ``[options.extras_require]`` section of
  ``setup.cfg``. Listed here are keys and values representing groups of extra
  dependencies of a certain topic. For example, the key ``docs`` lists dependencies
  required for building the documentation.

:pep:`508` specifies the format for requirements strings.

After modifying requirements, verify that the tests still pass and build process still
operates as expected.
