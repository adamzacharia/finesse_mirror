cdef extern from "math.h" nogil:
    double atan2(double y, double x)
    double cos(double arg)
    double exp(double arg)
    double fabs(double arg)
    double fmax(double x, double y)
    double log(double x)
    double sin(double arg)
    double sqrt(double arg)
    double asin(double arg)
    int isfinite(float arg)


## TODO (sjr) Used the fused type below on some functions
##            in this file for template-like behaviour

#ctypedef fused real_numeric_t: # non-complex numeric type
#    short
#    int
#    long
#    float
#    double

cdef double degrees(double x) nogil
cdef double radians(double x) nogil

cdef double msign(int n) nogil

cdef int nmin(int n, int m) nogil
cdef int nmax(int n, int m) nogil

cdef bint float_eq(double x, double y) nogil

cdef double factorial(int n) nogil

cdef double hermite(int n, double x) nogil
