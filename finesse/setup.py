"""Setup file"""

from setuptools import setup, Extension
from Cython.Distutils import build_ext

import numpy as np

REQUIREMENTS = [
    'numpy',
    'scipy',
    'matplotlib',
    'cython',
    'networkx'
]

EXTRAS = {
    'dev': ['sphinx',
            'sphinx_rtd_theme',
            'sphinxcontrib-bibtex',
            'numpydoc']
}

EXT_MODULES = [
    Extension("CMatrix",
              sources=["finesse/cmatrix.pyx"],
              libraries=['klu'],
              include_dirs=["./finesse/SuiteSparse/include/",
                            np.get_include()],
              library_dirs=['./finesse/SuiteSparse/lib/'],
              # Stops numpy version warning, cython uses an older API on purpose
              extra_compile_args=['-Wno-#warnings', '-O3'],
              # uncomment if ImportError invoked when executing run.py
              extra_link_args=['-Wl,-rpath,./finesse/SuiteSparse/lib/'],
              language="c",
             ),
]

for e in EXT_MODULES:
    e.cython_directives = {'embedsignature': True}

setup(
    name='finesse',
    ext_modules=EXT_MODULES,
    cmdclass={'build_ext': build_ext},
    install_requires=REQUIREMENTS,
    extras_require=EXTRAS
)
