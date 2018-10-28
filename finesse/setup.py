"""Setup file"""

from Cython.Distutils import build_ext
import pkg_resources
from setuptools import setup, Extension
import sys

def is_installed(requirement):
    try:
        pkg_resources.require(requirement)
    except pkg_resources.ResolutionError:
        return False
    return True

if not is_installed('numpy>=1.11.0'):
    print("Error: numpy needs to be installed first. "
          "You can install it via:\n$ pip install numpy",
          file=sys.stderr)
    exit(1)

def ext_modules():
    import numpy as np

    cmatrix_ext = Extension("CMatrix",
        sources=["finesse/cmatrix.pyx"],
        libraries=['klu'],
        include_dirs=["./finesse/SuiteSparse/include/",
                      np.get_include()],
        library_dirs=['./finesse/SuiteSparse/lib/'],
        # Stops numpy version warning, cython uses an older API on purpose
        extra_compile_args=['-Wno-#warnings', '-O3'],
        extra_link_args=['-Wl,-rpath,./finesse/SuiteSparse/lib/'],
        language="c",
    )

    exts = [cmatrix_ext]
    for e in exts: # needed for Sphinx documentation to work for cython modules
        e.cython_directives = {'embedsignature' : True}

    return exts

REQUIREMENTS = [
    'numpy',
    'scipy',
    'matplotlib',
    'cython',
    'networkx',
    'ply'
]

EXTRAS = {
    'dev': ['sphinx',
            'sphinx_rtd_theme',
            'sphinxcontrib-bibtex',
            'numpydoc']
}

setup(
    name='finesse',
    ext_modules=ext_modules(),
    cmdclass={'build_ext': build_ext},
    install_requires=REQUIREMENTS,
    extras_require=EXTRAS
)
