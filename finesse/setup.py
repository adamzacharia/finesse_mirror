import numpy as np

from distutils.core import setup
from distutils.extension import Extension
from Cython.Distutils import build_ext

ext_modules=[
    Extension("finesse.CMatrix",
              sources=["finesse/cmatrix.pyx"],
              libraries=['klu'],
              include_dirs=["./finesse/SuiteSparse/include/",
                            np.get_include()],
              library_dirs=['./finesse/SuiteSparse/lib/'],
              extra_compile_args=[
                                  '-Wno-#warnings' # Stops numpy version warning, cython uses an older API on purpose
                                 ],
              extra_link_args=['-Wl,-rpath,./finesse/SuiteSparse/lib/'], # uncomment if ImportError invoked when executing run.py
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
