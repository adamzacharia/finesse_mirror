"""Setup file"""

from Cython.Build import build_ext
import pkg_resources
from setuptools import setup, Extension, find_packages
import os, sys
from datetime import date

def is_installed(requirement):
    try:
        pkg_resources.require(requirement)
    except pkg_resources.ResolutionError:
        return False
    return True


def get_conda_paths():
    import os
    import sys
    try:
        library = sys.prefix
        #library = os.environ["CONDA_PREFIX"]
        if sys.platform == 'win32':
            library = os.path.join(library, "Library")
        return (os.path.join(library, "include"), os.path.join(library, "lib"))
    except KeyError:
        return (None, None)


if not is_installed('numpy>=1.11.0'):
    print('Error: numpy needs to be installed first. '
          'You can install it via:\n$ pip install numpy',
          file=sys.stderr)
    exit(1)


def ext_modules():
    import numpy as np

    conda_include, conda_lib = get_conda_paths()
    print("Conda include: ", conda_include)
    include_dirs = [np.get_include(), '/usr/include/suitesparse']
    library_dirs = []

    if conda_include is not None:
        include_dirs.append(conda_include)
        library_dirs.append(conda_lib)
    root_dir = os.path.abspath(os.path.dirname(__file__))
    cmatrix_ext = Extension(
        'CMatrix',
        sources=[root_dir+'/finesse/cmatrix.pyx'],
        libraries=['klu'],
        include_dirs=include_dirs,
        library_dirs=library_dirs,
        extra_compile_args=['-O3'],
        # Stops numpy version warning, cython uses an older API on purpose
        define_macros=[('NPY_NO_DEPRECATED_API', 'NPY_1_7_API_VERSION')],
        language='c',
    )

    exts = [cmatrix_ext]
    for e in exts:  # Needed for Sphinx documentation to work for cython
        e.cython_directives = {'embedsignature': True}

    return exts


REQUIREMENTS = [
    'numpy',
    'scipy',
    'matplotlib',
    'cython>=0.29',
    'networkx',
    'sly',
    'h5py',
    'click',
    'tabulate'
]

EXTRAS = {
    'dev': ['sphinx',
            'sphinx_rtd_theme',
            'sphinxcontrib-bibtex',
            'sphinxcontrib-katex',
            'numpydoc']
}

CLASSIFIERS =[
        "Development Status :: 3 - Alpha",
        "Topic :: Scientific/Engineering :: Physics",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: GNU General Public License v3 or later (GPLv3+)"
]

def read(fname):
    return open(os.path.join(os.path.dirname(__file__), fname)).read()

#vformat='3.0.dev0'
#version_format='3.0.dev0+{gitsha}'
#setup_requires=['setuptools-git-version'],

on_rtd = os.environ.get('READTHEDOCS', None) == 'True'
if on_rtd:
    setup(
        name='finesse',
        description = ("Finesse is a simulation program for laser interferometers"),
        license = "GPL",
        long_description=read('README.md'),
        long_description_content_type='text/markdown',
        packages=find_packages(),
        ext_package='finesse',
        ext_modules=ext_modules(),
        cmdclass={'build_ext': build_ext},
        install_requires=REQUIREMENTS,
        extras_require=EXTRAS,
        classifiers=CLASSIFIERS,
        entry_points={
            'console_scripts': [
                'kat3 = finesse.__main__:cli'
                ],
            }
        )
else:
    setup(
        name='finesse',
        description = ("Finesse is a simulation program for laser interferometers"),
        license = "GPL",
        long_description=read('README.md'),
        long_description_content_type='text/markdown',
        packages=find_packages(),
        ext_package='finesse',
        ext_modules=ext_modules(),
        cmdclass={'build_ext': build_ext},
        install_requires=REQUIREMENTS,
        extras_require=EXTRAS,
        classifiers=CLASSIFIERS,
        entry_points={
            'console_scripts': [
                'kat3 = finesse.__main__:cli'
                ],
            }
        )
