default:
	python3 setup.py build_ext -j 4 --inplace

debug:
	CYTHON_DEBUG=1 python3 setup.py build_ext -j 4 --inplace

# Build Cython extensions with the CYTHON_TRACE flag enabled to allow coverage tracking.
coverage:
	CYTHON_COVERAGE=1 python3 setup.py build_ext -j 4 --force --inplace

clean:
	find . -name "*.so" -type f -delete
	find . -name "*.dll" -type f -delete

realclean: clean
	git clean -fX

lint:
	pylint --rcfile=.pylintrc ./finesse/
