"""Setup file"""

from Cython.Build import build_ext
import pkg_resources
from setuptools import setup, Extension, find_packages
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

    cmatrix_ext = Extension(
        "CMatrix",
        sources=["finesse/cmatrix.pyx"],
        libraries=['klu'],
        include_dirs=[np.get_include(), "/usr/include/suitesparse"],
        # Stops numpy version warning, cython uses an older API on purpose
        extra_compile_args=['-Wno-#warnings', '-O3'],
        language="c",
    )

    exts = [cmatrix_ext]
    for e in exts:  # Needed for Sphinx documentation to work for cython
        e.cython_directives = {'embedsignature': True}

    return exts


REQUIREMENTS = [
    'numpy',
    'scipy',
    'matplotlib',
    'cython',
    'networkx',
    'sly',
    'h5py'
]

EXTRAS = {
    'dev': ['sphinx',
            'sphinx_rtd_theme',
            'sphinxcontrib-bibtex',
            'sphinxcontrib-katex',
            'numpydoc']
}

setup(
    name='finesse',
    packages=find_packages(),
    ext_package='finesse',
    ext_modules=ext_modules(),
    cmdclass={'build_ext': build_ext},
    install_requires=REQUIREMENTS,
    extras_require=EXTRAS,

)
