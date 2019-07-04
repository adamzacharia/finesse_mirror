.. _cython_guide:

Working with Finesse Cython extensions
======================================

For performance reasons, all of the code which involves factoring and solving the interferometer
matrix, and much of the code associated with the mathematically intensive tasks, must be written
in the form of Cython extensions in order to leverage the speed of the produced C code.

If you are new to Cython, or need a refresher on some key language concepts, then see
:ref:`cython_resources` for details from the developers.

Structure
---------

All Cython extensions in Finesse must be structured in the same way as the Python sub-modules. This
means that if your extension requires a definition file (`.pxd`) then it should exist in its own
directory / sub-package within the code, where this directory then contains a `__init__.pxd` file
if other Cython extensions need to interact with it and a `__init__.py` file if the Python code
requires access to the extension.

Additionally, similarly to the Python code, if your Cython extension is comprised of multiple `.pyx`
files then it should also exist in a separate directory (even if no `.pxd` files are needed).

For a brief summary on why it is important to follow the same structure as the Python package itself,
see this `FAQ answer <https://github.com/cython/cython/wiki/FAQ#how-to-compile-cython-with-subpackages>`_
on the Cython GitHub Wiki pages.

.. note::

    The name given to an extension in `setup.py` is important as it determines the location at which
    the resultant `.so` file is generated. All names are relative to the top-level :mod:`.finesse`
    module, so the name you give to an extension should correspond to its location in the package.

    For example, we have the following package structure (simplified):

    ::

        finesse
        ├── cmath
        │   ├── __init__.pxd
        │   ├── __init__.py
        │   ├── cmath.pxd
        │   └── cmath.pyx
        ├── utilities
        │   ├── __init__.py
        │   ├── maths.pyx
        │   └── ...
        ├── __init__.py
        ├── cmatrix.pyx
        ├── knm.pyx
        └── ...

    Here :mod:`.finesse.cmath` is a Cython extension module, :mod:`.finesse.utilities.maths` is a
    Cython extension which is part of the :mod:`.finesse.utilities` sub-module and :mod:`.finesse.cmatrix`
    and :mod:`.finesse.knm` are Cython extensions which are part of the top-level Finesse package
    directory. The names then given to these extensions in `setup.py` are correspondingly:

        - ``finesse.cmath`` extension --- name = ``"cmath.cmath"``
        - ``finesse.utilities.maths`` extension --- name = ``"utilities.maths"``
        - ``finesse.cmatrix`` extension --- name = ``"cmatrix"``
        - ``finesse.knm`` extension --- name = ``"knm"``

Using fast mathematical routines
--------------------------------

The sub-module :mod:`.finesse.cmath` is a Cython extension containing external declarations from
the C headers ``"math.h"`` and ``"complex.h"`` as well as namespaces (implemented as `cdef` classes
consisting purely of static-methods) defining "pure Cython" functions for use by other Cython extensions
in Finesse.

.. rubric:: The complex data type

One of the key elements exposed by :mod:`.finesse.cmath` to other Cython extensions is the C type
definition `complex_t` - defined as `np.complex128_t` which is just equivalent to the `double complex`
C type.

*Whenever your Cython extension requires complex numbers, always use this type definition rather than
defining your own or redefining from elsewhere.* To do this, simply add the following to your `.pyx` file(s)::

    from finesse.cmath cimport complex_t

.. rubric:: Importing ``"math.h"`` and ``"complex.h"`` functions from :mod:`.finesse.cmath`

If the fast function you need in your extension is one defined in these C headers then you can
simply import this function in your `.pyx` file(s) with::

    from finesse.cmath.cmath cimport <function_name>

And if this function is not yet included in the ``cdef extern`` block of ``finesse/cmath/cmath.pxd``
then simply add it as a declaration using the function signature given in the `Common Mathematical Functions C reference <https://en.cppreference.com/w/c/numeric/math>`_ or
`Complex Number Arithmetic C reference <https://en.cppreference.com/w/c/numeric/complex>`_.

.. rubric:: Importing custom fast arithmetic functions from :mod:`.finesse.cmath`

As well as C level header functions, you can also define and use custom mathematical routines
in / from :mod:`.finesse.cmath`. Due to the internal mechanics of Cython, these functions are
defined as part of `cdef` classes as `cdef` static-methods - effectively turning the class into a
namespace.

For example, one of the functions defined is ``finesse.cmath.ComplexMath.z_by_phr`` which takes a
complex number (of type ``double complex``) as the first argument and rotates it by an amount equal
to the second argument in radians.

A full breakdown of the namespaces (and functions in each namespace) is given in the :mod:`.finesse.cmath`
documentation.

.. note::

    If you are implementing a new function in :mod:`.finesse.cmath` then make sure to:

        - put it in the correct `cdef` class / namespace (or create a new one if necessary),
        - use the ``@staticmethod`` decorator and define it as a `cdef` function,
        - and only use code which will be translated directly into C with ideally no CPython
          API interaction (you can check this by looking at the generated `cmath.html` file in
          ``finesse/cmath/`` which is produced when building the Cython extensions).

You can import these custom functions you need into another Cython extension via their namespaces, e.g::

    from finesse.cmath cimport complex_t
    from finesse.cmath cimport ComplexMath # custom complex arithmetic routines
    from finesse.cmath cimport Gaussian # gaussian beam routines

    cpdef some_function(complex_t z, double nr, double lambda0):
        cdef:
            inv_z = ComplexMath.inv_complex(z)
            w0 = Gaussian.w0_size(z, nr, lambda0)

        # etc. ...

Importing mathematical routines from Python
-------------------------------------------

For reasons of performance and the internal mechanics of Cython, all the functions defined
in :mod:`.finesse.cmath` can only be used from other Cython extensions as they only expose
a C API. To use a fast maths routine from the Python code of Finesse, you will need to import
from :mod:`.finesse.utilities.maths`. This is a Cython extension which exposes fast functions
to Python.

Keep in mind, however, that this module does not expose Python wrappers of *all* the functions defined
in :mod:`.finesse.cmath` and likely will never need to as the mathematically heavy parts of
the code should be in Cython and so will `cimport` directly from :mod:`.finesse.cmath` anyway. If you
do, however, need to expose a function from this module to Python then you can follow the pattern
given in the example below::

    from finesse.cmath cimport complex_t
    from finesse.cmath cimport ComplexMath

    def z_by_phr(complex_t z, double phr):
        return ComplexMath.z_by_phr(z, phr)

Note the explicit typing of the function arguments here, this allows Cython to optimise the resultant
C code file. Also note that one cannot specify a return type for a `def` function, as CPython always
expects ``PyObject*`` for the return type of any Python function.

The main purpose of :mod:`.finesse.utilities.maths` is *not* to simply wrap definitions in :mod:`.finesse.cmath`,
as implied above. The functions in this module should be ones which are called often enough from the Python
code itself to warrant having a performance boosted version of the routine. A good example of this is the
:func:`.finesse.utilities.maths.apply_ABCD` function which is called by the beam tracing sub-module frequently.

Managing exceptions
-------------------

Any `cdef` function in Cython which has a typed return cannot report Python extensions to its caller. This
is because, when the return value is typed, it no longer returns a Python object (which is the default
behaviour of all Cython, and Python, functions). As a result, in a function such as the one below::

    cdef double inv_double(double x):
        if x == 0.0:
            raise ValueError("Division by zero.")

        return 1.0/x

the exception, in this case a ``ValueError`` instance, will be created, reported and destroyed all within
the function scope. The function will then `return` the default return type value from the raised
exception point - in this case, it would return a value of `0.0` if `x == 0.0`.

There are two solutions to this problem, but in the Finesse Cython code we should only use one of these
solutions - this is detailed below. The other solution is to not declare a return type for any `cdef`
function which can raise an exception, such that the return type is then `PyObject*`. This is not ideal,
however, as it doesn't allow Cython to fully-optimise the C source file it produces - more specifically,
it results in calls to the CPython API functions: ``__Pyx_XDECREF``, ``__Pyx_XGIVEREF`` and ``__Pyx_AddTraceback``
which are required when dealing with Python objects.

The solution which we use instead is documented in `Cython error return values <http://docs.cython.org/en/latest/src/userguide/language_basics.html#error-return-values>`_.
Here, one explicitly declares that the function can raise and provides a value (of the same type as
the return) which indicates that the function has raised. Following this, the general pattern we use
is then shown in this pseudo-code snippet::

    # Ty is the type of the parameter we want to compute with the function
    cdef int func(Ty* result, other_args...) except -1:
        if variable in other_args is invalid:
            raise an exception

        # ...
        # do some calculations using other_args
        # ...

        # note this is equivalent to *result = ... in C, Cython uses array
        # access for pointers as *result is not valid Python syntax
        result[0] = ...

        return 0

This pattern informs Cython that an exception has been thrown when `func` returns -1. Cython then goes
off and deals with reporting this to the caller and handles the traceback.

Checking a Cython extension for CPython interaction
---------------------------------------------------

When installing Finesse, during the build process of the Cython extensions, HTML files are generated
for all `.pyx` files which show the level of interaction each line has with the Python Virtual Machine.

TODO include image (e.g. screenshot from knm.html)

.. _cython_documenting:

Documenting Cython extensions
-----------------------------

Writing documentation for the Cython parts of Finesse works largely the same as for the Python
parts, but with a few subtleties arising due to the implict use of types. One of the key things
to note is that any `cdef` functions (regardless of whether they exist as part of a `cdef` class or
not) with docstrings will not be documented during the Sphinx build process - this should be fairly
obvious given that `cdef` functions are not exposed to the Python API. This is not a problem for the
most part, as only Finesse developers involved with writing Cython extensions will use `cdef` functions;
everything accessible by Finesse users (i.e. everything *but* `cdef` functions) is documentable.

.. _cython_resources:

Useful resources
----------------

`The Cython documentation <https://cython.readthedocs.io/en/latest/>`_
    for the documentation.

`Cython for NumPy users <https://cython.readthedocs.io/en/latest/src/userguide/numpy_tutorial.html#numpy-tutorial>`_
    on the use of Cython with NumPy.

`Musings on Cython <https://notes-on-cython.readthedocs.io/en/latest/index.html>`_
    for details on the ways of declaring functions in Cython, with profiling for real numerical problems.

`Managing exceptions <http://freshkiss3d.gforge.inria.fr/dev/exceptions.html>`_
    a note on raising exceptions from `cdef` functions.
