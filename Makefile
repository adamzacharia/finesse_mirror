default:
	python3 setup.py build_ext --inplace

# Build Cython extensions with the CYTHON_TRACE flag enabled to allow coverage tracking.
coverage:
	python3 setup.py build_ext --force --inplace --define CYTHON_TRACE --define CYTHON_TRACE_NOGIL

clean:
	find . -name "*.so" -type f -delete
	find . -name "*.dll" -type f -delete

realclean: clean
	git clean -fX

lint:
	pylint --rcfile=.pylintrc ./finesse/
