You need to build SparseSuite and make sure all the dynamic libraries are in
the SuiteSparse/lib folder. Building SuiteSparse takes a while. Might look
like it is hanging at some points... All you need to do at this point is run:
```bash
make
```
This should build Suitesparse and the cython module.

To run the test scripts, you need to run:
```bash
pip install -e /path/to/setup.py
```
This will install the package in develop mode, so any changes you make to this
repository will be insantly reflected system-wide.

	
	
IGNORE, old build commands kept for reference:
    export LD_LIBRARY_PATH=./SuiteSparse/lib/
    cd ./GraphBLAS
	make library
	cp build/*.dylib ../lib/
