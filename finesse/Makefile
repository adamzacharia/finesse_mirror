default:
	cd ./finesse/SuiteSparse; make library
	python3 setup.py build_ext --build-lib finesse
	
clean:
	rm -f ./finesse/*.so
	rm -f ./finesse/components/*.so
	rm -f ./finesse/*.so
	rm -f ./finesse/components/*.so

realclean: clean
	cd ./finesse/SuiteSparse; make clean
	
lint:
	pylint --rcfile=.pylintrc ./finesse/