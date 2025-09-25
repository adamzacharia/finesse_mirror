# Detect number of threads to build with.
ifndef CPU_COUNT
	NUM_THREADS = 1
	UNAME_S := $(shell uname -s)
	ifeq ($(UNAME_S),Linux)
		NUM_THREADS = $(shell nproc || 1)
	endif
	ifeq ($(UNAME_S),Darwin)
		NUM_THREADS = $(shell sysctl -n hw.physicalcpu)
	endif
	ifeq ($(findstring MSYS_NT,$(UNAME_S)),MSYS_NT)
		NUM_THREADS = ${NUMBER_OF_PROCESSORS}
	endif
else
	NUM_THREADS = $(CPU_COUNT)
endif

# use mamba when available because it is faster
ifeq ($(shell mamba 2> /dev/null || echo 0), 0)
	CONDA_CMD = conda
else
	CONDA_CMD = mamba
endif

# Ideally we should use a packaging tool command like pip here instead of just `python
# setup.py build_ext` because calling `setup.py` directly does not respect PEP 517 and
# does not regenerate version.py when it's deleted (e.g. with a `make realclean`) and
# does not build in an isolated environment. Unfortunately the pip command is far
# slower, and rebuilds extensions even if nothing has changed, so for now we keep the
# `setup.py` command and instead just make sure that the build dependencies specified in
# `pyproject.toml` are present in the local environment, which seems to allow version.py
# to get rebuilt.

#ifeq ($(findstring MSYS_NT,$(UNAME_S)),MSYS_NT)
## See https://gitlab.com/ifosim/finesse/finesse3/-/issues/438
## See https://gitlab.com/ifosim/finesse/finesse3/-/issues/463
#	BUILD_CMD = python setup.py build_ext -j $(NUM_THREADS) --inplace --compiler=msvc
#	CONDA_YML = environment-win.yml
#else
#	BUILD_CMD = python setup.py build_ext -j $(NUM_THREADS) --inplace
#	CONDA_YML = environment.yml
#endif

BUILD_CMD = python setup.py build_ext -j $(NUM_THREADS) --inplace
CONDA_YML = environment.yml

build-cython:
	$(BUILD_CMD)

debug-cython:
	CYTHON_DEBUG=1 $(BUILD_CMD)

# Build Cython extensions with the CYTHON_TRACE flag enabled to allow coverage tracking.
coverage-cython:
	CYTHON_COVERAGE=1 $(BUILD_CMD)

clean:
	if [ -d builddir ];then \
		find builddir -type f -name "*.[ch]" -delete ; \
		find builddir -type d -empty -delete ;\
	fi
	find . -name "*.so" -type f -delete
	find . -name "*.dll" -type f -delete
	find . -name "*.pyd" -type f -delete

###########################
# development environment #
###########################

ENVNAME =  finesse3-env
ADDITIONALENV = additional_packages.yml

# Setting the environment on run only if it is not the active one
# cause problem otherwise
ifeq ($(CONDA_DEFAULT_ENV), $(ENVNAME))
	CONDA_RUN = $(CONDA_CMD) run
else
	CONDA_RUN = $(CONDA_CMD) run -n $(ENVNAME)
endif

# Create/recreate a mamba environment with editable finesse packages, dependencies, and jupyterlab
$(ENVNAME): $(ADDITIONALENV)
	# Remove previous environment
	-$(CONDA_CMD) env remove -y -n $(ENVNAME)
	# ==> Error message is expected if you are creating the environment for the first time !!"

	# (Re)creating the environment
	$(CONDA_CMD) env create -y -f $(CONDA_YML) -n $(ENVNAME)

	# Add additional_packages
	$(CONDA_CMD) install -y -n $(ENVNAME) -f additional_packages.yml

	# Add finesse as editable
	$(CONDA_RUN) pip install --editable .


define DEFAULT_ADDITIONAL_PACKAGES
# Additional packages to install in the finesse3-env environment
# This file is not managed by git. Modify it to add what you need.
channels:
    - conda-forge
dependencies:
    - jupyterlab
    - jupyterlab-myst
endef

additional_packages.yml:
	$(file > $@,$(DEFAULT_ADDITIONAL_PACKAGES))
