default:
	python3 setup.py build_ext --build-lib .
	
clean:
	rm -f ./finesse/*.so
	rm -f ./finesse/components/*.so
	rm -f ./finesse/detectors/*.so
	rm -f ./finesse/cmatrix.c

realclean: clean
	
lint:
	pylint --rcfile=.pylintrc ./finesse/
