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


    include_dirs = ['.', np.get_include()]
    library_dirs = []

    USR_SUITESPARSE_PATH = "/usr/include/suitesparse"
    if os.path.exists(USR_SUITESPARSE_PATH):
        include_dirs.append(USR_SUITESPARSE_PATH)

    conda_include, conda_lib = get_conda_paths()
    if conda_include is not None:
        CONDA_SUITESPARSE_PATH = os.path.join(conda_include, "suitesparse")
        if os.path.exists(CONDA_SUITESPARSE_PATH):
            include_dirs.append(CONDA_SUITESPARSE_PATH)

        include_dirs.append(conda_include)
        library_dirs.append(conda_lib)

    if "library_dirs" in kwargs:
        ldirs = kwargs["library_dirs"]
        if isinstance(ldirs, str):
            ldirs = [ldirs]

        library_dirs += ldirs

    libraries = None
    if "libraries" in kwargs:
        libs = kwargs["libraries"]
        if isinstance(libs, str):
            libs = [libs]

        libraries = libs

    # defining the below causes compilation to break on Windows (may need testing again though)
    if SYS_NAME == "Windows":
        define_macros = None
    else:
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
    if SYS_NAME == "Darwin":
        open_mp_args = {"extra_compile_args" : ['-Xpreprocessor', '-fopenmp'],
                        "extra_link_args" : ['-liomp5']}
    else:
        open_mp_args = {"extra_compile_args" : '-fopenmp', "extra_link_args" : '-fopenmp'}

    if SYS_NAME == "Windows":
        # FIXME this still doesn't work - see Issue #15
        cmatrix_args = {
            "libraries" : ['amd', 'umfpack', 'ccolamd', 'cholmod', 'camd', 'klu', 'suitesparseconfig']
        }
    else:
        cmatrix_args = {"libraries" : 'klu'}

    ext_args = [
        ("cmath/cmath.pyx", {}),
        ("constants.pyx", {}),
        ("cmatrix.pyx", cmatrix_args),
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

    if SYS_NAME == "Windows":
        num_jobs = 0
    else:
        num_jobs = os.cpu_count()

    # annotate flag produces html files showing level of python interaction in each cython file
    return cythonize(exts, annotate=True, language_level=3, nthreads=num_jobs,
                     compiler_directives={
                         "embedsignature" : True,
                         "cdivision" : True
                     })


EXTRAS = {
    'dev': ['sphinx >= 2.1.1',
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

if SYS_NAME != "Windows":
    make_parallel_build()

setup(
    name='finesse',
    use_scm_version={
        "write_to" : "finesse/version.py"
    },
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
    setup_requires=["setuptools_scm"],
    extras_require=EXTRAS,
    classifiers=CLASSIFIERS,
    entry_points={
        'console_scripts': [
            'kat3 = finesse.__main__:cli'
            ],
        }
    )
