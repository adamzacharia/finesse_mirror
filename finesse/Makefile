default:
	cd ./finesse/SuiteSparse; make library
	python setup.py build_ext --build-lib finesse
	
clean:
	cd ./finesse/SuiteSparse; make clean
	rm ./finesse/*.so
