The ``finesse.cymath`` extension
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Using fast mathematical routines
````````````````````````````````

The sub-module :mod:`.finesse.cymath` is a Cython extension containing external
declarations from the C headers ``"math.h"`` and ``"complex.h"`` as well as C
implemented functions defining common mathematical routines required for the various
parts of Finesse. Where applicable, these methods are declared as ``cpdef`` such that
they can be used from other Cython extensions (as a fast C function call) and Python
modules (as a slower Python function call). Note that it is only the function call
overhead that is different for any ``cpdef`` function - the code inside is implemented
in pure C for all :mod:`.finesse.cymath` functions and this is the same for both the
generated C function and Python function.

.. rubric:: The complex data type

One of the key elements exposed by :mod:`.finesse.cymath` to other Cython extensions is
the C type definition `complex_t` - defined as `np.complex128_t` which is just
equivalent to the `double complex` C type.

*Whenever your Cython extension requires complex numbers, always use this type
definition rather than defining your own or redefining from elsewhere.* To do this,
simply add the following to your `.pyx` file(s)::

    from finesse.cymath cimport complex_t

.. rubric:: Importing ``"math.h"`` and ``"complex.h"`` functions from :mod:`.finesse.cymath`

If the fast function you need in your extension is one defined in these C headers then
you can simply import this function in your `.pyx` file(s) with, e.g.::

    from finesse.cymath.math cimport <function_name>

And if this function is not yet included in the ``cdef extern`` block of, e.g.,
``finesse/cymath/math.pxd`` then simply add it as a declaration using the function
signature given in the `Common Mathematical Functions C reference
<https://en.cppreference.com/w/c/numeric/math>`_ (or `Complex Number Arithmetic C
reference <https://en.cppreference.com/w/c/numeric/complex>`_ for
``finesse/cymath/complex.pxd``).

.. rubric:: Importing custom fast arithmetic functions from :mod:`.finesse.cymath`
