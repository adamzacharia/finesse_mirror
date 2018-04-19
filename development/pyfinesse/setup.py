import numpy as np

from distutils.core import setup
from distutils.extension import Extension
from Cython.Distutils import build_ext

# setup(
#   name = 'GraphBLAS',
#   ext_modules=[ 
#     Extension("GraphBLAS", 
#               sources=["graphblas.pyx", "usercomplex.c"],
#               # libraries=["./SuiteSparse/KLU/Lib/libklu.a",
#               #             "./SuiteSparse/GraphBLAS/Source/graphblas.a"],
#               libraries=['klu', 'graphblas'],
#               include_dirs=["./SuiteSparse/include/",
#                             "./SuiteSparse/GraphBLAS/Include/",
#                             np.get_include()],
#               library_dirs=['./SuiteSparse/lib/'],
#               #extra_objects=["./SuiteSparse/KLU/Lib/libklu.a",
#               #                "./SuiteSparse/GraphBLAS/Source/graphblas.a"],
#               extra_compile_args=[
#                                   '-Wno-strict-prototypes', # Stops inconsequential prototype warnings from GraphBlas.h
#                                   '-Wno-#warnings' # Stops numpy version warning, cython uses an older API on purpose
#                                 ],
#               extra_link_args=['-Wl,-rpath,./SuiteSparse/lib/'], # uncomment if ImportError invoked when executing run.py
#               language="c",
#               ),
#     ],
#   cmdclass = {'build_ext': build_ext},
# )

ext_modules=[ 
    Extension("CMatrix", 
              sources=["cmatrix.pyx"],
              libraries=['klu'],
              include_dirs=["./SuiteSparse/include/",
                            np.get_include()],
              library_dirs=['./SuiteSparse/lib/'],
              extra_compile_args=[
                                  '-Wno-#warnings' # Stops numpy version warning, cython uses an older API on purpose
                                 ],
              extra_link_args=['-Wl,-rpath,./SuiteSparse/lib/'], # uncomment if ImportError invoked when executing run.py
              language="c",
              ),
    ]

for e in ext_modules:
    e.cython_directives = {'embedsignature': True}

setup(
  name = 'CMatrix',
  ext_modules=ext_modules,
  cmdclass = {'build_ext': build_ext},
)