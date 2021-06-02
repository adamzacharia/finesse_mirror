# Detect number of threads to build with.
ifndef CPU_COUNT
OS = $(shell uname -s)
ifeq ($(OS), Linux)
NUM_THREADS = $(shell grep -c ^processor /proc/cpuinfo)
else ifeq ($(OS), Darwin)
NUM_THREADS = $(shell system_profiler | awk '/Number of CPUs/ {print $$4}{next;}')
else
NUM_THREADS = 1
endif
else
# Override detected count with CPU_COUNT environment variable if exists.
override NUM_THREADS = $(CPU_COUNT)
endif

BUILD_CMD = python setup.py build_ext -j $(NUM_THREADS) --inplace

default:
	$(BUILD_CMD)

debug:
	CYTHON_DEBUG=1 $(BUILD_CMD)

# Build Cython extensions with the CYTHON_TRACE flag enabled to allow coverage tracking.
coverage:
	CYTHON_COVERAGE=1 $(BUILD_CMD)

clean:
	find . -name "*.so" -type f -delete
	find . -name "*.dll" -type f -delete

realclean: clean
	git clean -fX

lint:
	pylint --rcfile=.pylintrc ./finesse/
