"""Setup file"""
from setuptools import setup, find_packages
from Cython.Build import build_ext, cythonize
from Cython.Distutils import Extension
import pkg_resources
import os
import sys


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
    include_dirs = ['.', np.get_include(), '/usr/include/suitesparse']
    library_dirs = []
    # Stops numpy version warning, cython uses an older API on purpose
    define_macros = [('NPY_NO_DEPRECATED_API', 'NPY_1_7_API_VERSION')]

    if conda_include is not None:
        include_dirs.append(conda_include)
        library_dirs.append(conda_lib)
    root_dir = os.path.abspath(os.path.dirname(__file__))
    cmatrix_ext = Extension(
        'cmatrix',
        sources=[root_dir+'/finesse/cmatrix.pyx'],
        libraries=['klu'],
        include_dirs=include_dirs,
        library_dirs=library_dirs,
        extra_compile_args=['-O3'],
        define_macros=define_macros,
        language='c',
    )
    constants_ext = Extension(
        "constants",
        sources=[root_dir+"/finesse/constants.pyx"],
        include_dirs=include_dirs,
        library_dirs=library_dirs,
        extra_compile_args=['-O3'],
        define_macros=define_macros,
        language='c',
    )
    cmath_ext = Extension(
        "cmath.cmath",
        sources=[root_dir+"/finesse/cmath/cmath.pyx"],
        include_dirs=include_dirs,
        library_dirs=library_dirs,
        extra_compile_args=['-O3'],
        define_macros=define_macros,
        language='c',
    )
    knm_ext = Extension(
        "knm",
        sources=[root_dir+"/finesse/knm.pyx"],
        include_dirs=include_dirs,
        library_dirs=library_dirs,
        # TODO (sjr) detect if we are on Windows, if so use '/openmp' instead of '-fopenmp' here
        extra_compile_args=['-O3', '-fopenmp'],
        extra_link_args=['-fopenmp'],
        define_macros=define_macros,
        language='c'
    )
    util_math_ext = Extension(
        "utilities.maths",
        sources=[root_dir+"/finesse/utilities/maths.pyx"],
        include_dirs=include_dirs,
        library_dirs=library_dirs,
        extra_compile_args=['-O3'],
        define_macros=define_macros,
        language='c',
    )

    exts = [
        cmatrix_ext,
        constants_ext,
        cmath_ext,
        knm_ext,
        util_math_ext
    ]
    for e in exts:
        # TODO (sjr) these aren't getting applied somehow,
        # using #cython: cdivision=True at top of .pyx files for now
        e.cython_directives["embedsignature"] = True
        #    # All division operations should be C based - no division-by-zero checking
        #    # -> see: https://github.com/cython/cython/wiki/enhancements-division for more details
        e.cython_directives["cdivision"] = True
    # produce html files showing level of python interaction in each cython file
    return cythonize(exts, annotate=True, language_level=3)


REQUIREMENTS = [
    'numpy',
    'scipy',
    'matplotlib',
    'cython>=0.29',
    'networkx',
    'sympy',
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

CLASSIFIERS = [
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


MAJOR = 0
MINOR = 0
MICRO = 0
VERSION = f"{MAJOR}.{MINOR}.{MICRO}"


# Return the git revision
def git_version():
    import subprocess
    try:
        rev = subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'])
        rev = rev.decode('ascii').strip()
        count = subprocess.check_output(['git', 'rev-list', '--count', 'HEAD'])
        count = count.decode('ascii').strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        rev = "Unknown"
    return f"{count}.{rev}"


# Write version info
def write_version_py(filename='finesse/version.py'):
    f = open(filename, 'w')
    try:
        f.write(f"# THIS FILE IS GENERATED FROM FINESSE SETUP.PY\n"
                f"version = '{VERSION}'\n"
                f"git_revision = '{git_version()}'\n")
    finally:
        f.close()


write_version_py()

setup(
    name='finesse',
    description=("Finesse is a simulation program for laser interferometers"),
    license="GPL",
    long_description=read('README.md'),
    long_description_content_type='text/markdown',
    packages=find_packages(),
    ext_package='finesse',
    ext_modules=ext_modules(),
    cmdclass={'build_ext': build_ext},
    zip_safe=False,
    package_data={
        'finesse': ['plotting/style/*.mplstyle', 'cmath/*.pxd']
    },
    install_requires=REQUIREMENTS,
    extras_require=EXTRAS,
    classifiers=CLASSIFIERS,
    entry_points={
        'console_scripts': [
            'kat3 = finesse.__main__:cli'
            ],
        }
    )
