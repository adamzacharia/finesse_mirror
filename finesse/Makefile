default:
	python3 setup.py build_ext --build-lib finesse
	
clean:
	rm -f ./finesse/*.so
	rm -f ./finesse/components/*.so
	rm -f ./finesse/detectors/*.so

realclean: clean
	
lint:
	pylint --rcfile=.pylintrc ./finesse/
