"""Setup file"""
from setuptools import setup, find_packages
from Cython.Build import build_ext, cythonize
from Cython.Distutils import Extension
import pkg_resources
import os
import sys
import platform

SYS_NAME = platform.system()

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

def make_extension(relpath, **kwargs):
    import numpy as np

    def construct_ext_name(rp):
        names = []
        leading, trailing = os.path.split(rp)

        while trailing != '':
            names.append(trailing)

            leading, trailing = os.path.split(leading)

        names.reverse()
        if names[-1].endswith('.pyx'):
            names[-1] = names[-1].split('.')[0]

        return ".".join(names)

    conda_include, conda_lib = get_conda_paths()
    include_dirs = ['.', np.get_include(), '/usr/include/suitesparse']
    library_dirs = []

    if conda_include is not None:
        include_dirs.append(conda_include)
        library_dirs.append(conda_lib)

    libraries = None
    if "libraries" in kwargs:
        libs = kwargs["libraries"]
        if isinstance(libs, str):
            libs = [libs]

        libraries = libs

    # Stops numpy version warning, cython uses an older API on purpose
    define_macros = [('NPY_NO_DEPRECATED_API', 'NPY_1_7_API_VERSION')]

    extra_compile_args = ['-O3']
    if "extra_compile_args" in kwargs:
        eca = kwargs["extra_compile_args"]
        if isinstance(eca, str):
            eca = [eca]

        extra_compile_args += eca

    extra_link_args = None
    if "extra_link_args" in kwargs:
        ela = kwargs["extra_link_args"]
        if isinstance(ela, str):
            ela = [ela]

        extra_link_args = ela

    root_dir = os.path.abspath(os.path.dirname(__file__))
    finesse_dir = os.path.join(root_dir, 'finesse')

    ext_name = construct_ext_name(relpath)
    sources = [os.path.join(finesse_dir, relpath)]

    return Extension(
        ext_name, sources,
        include_dirs=include_dirs, library_dirs=library_dirs, libraries=libraries,
        extra_compile_args=extra_compile_args, extra_link_args=extra_link_args,
        define_macros=define_macros,
        language='c'
    )

def ext_modules():
    # TODO add necessary extra arguments when using OpenMP on different systems - see Issue #17
    #      -> optimisation/cython branch shouldn't be merged back into master until this is resolved
    open_mp_args = {"extra_compile_args" : '-fopenmp', "extra_link_args" : '-fopenmp'}
    ext_args = [
        ("cmath/cmath.pyx", {}),
        ("constants.pyx", {}),
        ("cmatrix.pyx", {"libraries" : 'klu'}),
        ("simulations/base.pyx", {}),
        ("knm.pyx", open_mp_args),
        ("components/matrixfill.pyx", {}),
        ("detectors/compute/camera.pyx", open_mp_args),
        ("detectors/compute/power.pyx", open_mp_args),
        ("utilities/maths.pyx", {})
    ]

    exts = []
    for ext_rel_path, args in ext_args:
        exts.append(make_extension(ext_rel_path, **args))

    num_jobs = os.cpu_count()

    # annotate flag produces html files showing level of python interaction in each cython file
    return cythonize(exts, annotate=True, language_level=3, nthreads=num_jobs,
                     compiler_directives={
                         "embedsignature" : True,
                         "cdivision" : True
                     })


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

def read_requirements(fname):
    reqfile = read(fname)
    reqs = []
    for requirement in reqfile.splitlines():
        requirement = requirement.strip()
        if "sphinx" in requirement or requirement == "pylint" or requirement == "numpydoc":
            continue
        reqs.append(requirement)
    return reqs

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


def make_parallel_build():
    import multiprocessing
    import pickle

    def build_extensions(self):
        """
        Function to monkey-patch Cython.Build.build_ext.build_extensions to
        build extensions in parallel.
        """
        self.check_extensions_list(self.extensions)
        num_jobs = os.cpu_count()
        try:
            with multiprocessing.Pool(num_jobs) as pool:
                pool.map(self.build_extension, self.extensions)
        except pickle.PicklingError:
            for ex in self.extensions:
                self.build_extension(ex)

    build_ext.build_extensions = build_extensions


write_version_py()
make_parallel_build()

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
        'finesse': ['plotting/style/*.mplstyle', 'cmath/*.pxd', 'simulations/*.pxd']
    },
    install_requires=read_requirements("requirements.txt"),
    extras_require=EXTRAS,
    classifiers=CLASSIFIERS,
    entry_points={
        'console_scripts': [
            'kat3 = finesse.__main__:cli'
            ],
        }
    )
