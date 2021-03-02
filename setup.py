"""Setup file"""
from setuptools import setup, find_packages
from Cython.Build import build_ext, cythonize
from Cython.Distutils import Extension
import os
import sys
import platform

SYS_NAME = platform.system()


def get_conda_paths():
    try:
        library = sys.prefix
        # library = os.environ["CONDA_PREFIX"]
        if sys.platform == "win32":
            library = os.path.join(library, "Library")
        return (os.path.join(library, "include"), os.path.join(library, "lib"))
    except KeyError:
        return (None, None)


def make_extension(relpath, **kwargs):
    import numpy as np

    root_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), "src")
    finesse_dir = os.path.join(root_dir, "finesse")

    def construct_ext_name(rp):
        names = []
        leading, trailing = os.path.split(rp)

        while trailing != "":
            names.append(trailing)

            leading, trailing = os.path.split(leading)

        names.reverse()
        if names[-1].endswith(".pyx"):
            names[-1] = names[-1].split(".")[0]

        return ".".join(names)

    include_dirs = [finesse_dir, np.get_include()]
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

    # Stops numpy version warning, cython uses an older API on purpose
    define_macros = [
        ("NPY_NO_DEPRECATED_API", "NPY_1_7_API_VERSION"),
        # ("CYTHON_TRACE", "1"),
    ]

    extra_compile_args = [
        "-O3",
        "-Wno-unused-function",
        "-Wno-unused-variable",
        # "-DCYTHON_WITHOUT_ASSERTIONS"
    ]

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

    ext_name = "finesse." + construct_ext_name(relpath)
    sources = [os.path.join(finesse_dir, relpath)]

    return Extension(
        ext_name,
        sources,
        include_dirs=include_dirs,
        library_dirs=library_dirs,
        libraries=libraries,
        extra_compile_args=extra_compile_args,
        extra_link_args=extra_link_args,
        define_macros=define_macros,
        language="c",
    )


def ext_modules():
    if SYS_NAME == "Darwin":
        open_mp_args = {
            "extra_compile_args": ["-Xpreprocessor", "-fopenmp"],
            "extra_link_args": ["-liomp5"],
        }
    else:
        open_mp_args = {"extra_compile_args": "-fopenmp", "extra_link_args": "-fopenmp"}

    cmatrix_args = {"libraries": "klu"}

    ext_args = [
        ("cymath/complex.pyx", {}),
        ("cymath/math.pyx", {}),
        ("cymath/gaussbeam.pyx", {}),
        ("cymath/homs.pyx", {}),
        ("tree.pyx", {}),
        ("constants.pyx", {}),
        ("frequency.pyx", {}),
        ("symbols.pyx", {}),
        ("parameter.pyx", {}),
        ("cyexpr.pyx", {}),
        ("element.pyx", {}),
        ("cmatrix.pyx", cmatrix_args),
        ("knm/matrix.pyx", {}),
        ("knm/bayerhelms.pyx", open_mp_args),
        ("simulations/base.pyx", {}),
        ("simulations/basematrix.pyx", {}),
        ("simulations/KLU.pyx", {}),
        ("components/workspace.pyx", {}),
        ("components/mechanical.pyx", {}),
        ("components/modal/workspace.pyx", {}),
        ("components/modal/mirror.pyx", {}),
        ("components/modal/beamsplitter.pyx", {}),
        ("components/modal/signal.pyx", {}),
        ("components/modal/space.pyx", {}),
        ("components/modal/laser.pyx", {}),
        ("components/modal/lens.pyx", {}),
        ("components/modal/modulator.pyx", {}),
        ("components/modal/isolator.pyx", {}),
        ("components/modal/cavity.pyx", {}),
        ("components/modal/variable.pyx", {}),
        ("components/modal/squeezer.pyx", {}),
        ("detectors/workspace.pyx", {}),
        ("detectors/compute/amplitude.pyx", {}),
        ("detectors/compute/camera.pyx", open_mp_args),
        ("detectors/compute/power.pyx", open_mp_args),
        ("detectors/compute/quantum.pyx", {}),
        ("detectors/compute/gaussian.pyx", {}),
        ("tracing/ctracer.pyx", {}),
        ("tracing/tools.pyx", {}),
        ("analysis/runners.pyx", {}),
        ("solutions/base.pyx", {}),
        ("solutions/array.pyx", {}),
    ]

    exts = []
    for ext_rel_path, args in ext_args:
        exts.append(make_extension(os.path.normpath(ext_rel_path), **args))

    if (SYS_NAME == "Windows") or (SYS_NAME == "Darwin"):
        num_jobs = 0
    else:
        num_jobs = os.cpu_count()

    # See https://cython.readthedocs.io/en/latest/src/userguide/source_files_and_compilation.html#compiler-directives
    # for in-depth details on the options for compiler directives
    compiler_directives = {
        # Embeds call signature in docstring of Python visible functions
        "embedsignature": True,
        # No checks are performed on division by zero (for big perfomance boost)
        "cdivision": True,
    }
    # TODO (sjr) If some 'debug' variable or something is set then add
    #            "profile": True to this dict. And / or if some 'coverage'
    #            variable is set then put "linetrace": True in the dict.

    ## Naively, this could be something as simple as:
    ##
    ## if "--debug" in sys.argv:
    ##     compiler_directives["profile"] = True
    ##     sys.argv.remove("--debug")
    ##
    ## if "--coverage" in sys.argv:
    ##     compiler_directives["linetrace"] = True
    ##     sys.argv.remove("--coverage")
    ##     # NOTE (sjr) Could even check for this above and pass
    ##                  define_macros = [("CYTHON_TRACE_NOGIL", "1")]
    ##                  to each Extension arg rather than needing do
    ##                  use --define in Makefile target

    return cythonize(
        exts,
        # Produces HTML files showing level of CPython interaction
        # per-line of each Cython extension (.pyx) file
        annotate=True,
        language_level=3,
        nthreads=num_jobs,
        compiler_directives=compiler_directives,
        gdb_debug=True,
    )


### NOTE See https://finesse.readthedocs.io/en/latest/developer/codeguide/requirements.html

REQUIRES = [
    "numpy",
    "scipy",
    "matplotlib",
    "cython",
    "networkx",
    "sly",
    "h5py",
    "click",
    "click-default-group",
    "tabulate",
    "deprecated",
]

EXTRAS = {
    "dev": [
        "sphinx",
        "sphinx_rtd_theme",
        # Can't use latest sphinxcontrib-bibtex version due to a dependency incompatibility as of
        # 2020-12-14 (https://github.com/executablebooks/jupyter-book/issues/1137). The version
        # pinning can be removed once Jupyter Book > 0.8.3 is released.
        "sphinxcontrib-bibtex < 2.0.0",
        "sphinxcontrib-katex",
        "jupyter-sphinx",
        "numpydoc",
        "pytest",
        "pytest-cov",
        # Can't use latest coverage version due to Cython bug as of 2020-11-26
        # (https://github.com/cython/cython/issues/3515).
        "coverage == 4.5.4",
        "pycobertura",
        "Faker",
        "black",
        "pre-commit",
        "pylint",
        "flake8",
        "flake8-bugbear",
        "hypothesis",
        "reslate",
    ],
    "graphviz": ["pygraphviz",],
}

CLASSIFIERS = [
    "Development Status :: 3 - Alpha",
    "Topic :: Scientific/Engineering :: Physics",
    "Intended Audience :: Science/Research",
    "License :: OSI Approved :: GNU General Public License v3 or later (GPLv3+)",
]


def read(fname):
    return open(os.path.join(os.path.dirname(__file__), fname)).read()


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


if __name__ == "__main__" and SYS_NAME != "Windows":
    # parallel build behaves strangely on Windows (doesn't seem any faster anyway)
    # so disable for Windows platforms for now
    make_parallel_build()

setup(
    # package descriptions
    name="finesse",
    description=("Finesse is a simulation program for laser interferometers"),
    long_description=read("README.md"),
    long_description_content_type="text/markdown",
    # versioning
    use_scm_version={"write_to": "src/finesse/version.py"},
    # packages and extensions
    packages=find_packages("src"),
    package_dir={"": "src"},
    ext_modules=ext_modules(),
    cmdclass={"build_ext": build_ext},
    zip_safe=False,
    package_data={
        "finesse": [
            "plotting/style/*.mplstyle",
            "finesse.ini",  # Base config file.
            "usr.ini.dist",  # Barebone user config file.
        ]
    },
    # requirements
    python_requires=">=3.7",
    install_requires=REQUIRES,
    setup_requires=["setuptools_scm", "numpy"],
    extras_require=EXTRAS,
    # other
    license="GPL",
    classifiers=CLASSIFIERS,
    # CLI
    entry_points={"console_scripts": ["kat3 = finesse.__main__:cli"]},
)
