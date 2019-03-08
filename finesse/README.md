You need to build SparseSuite and make sure all the dynamic libraries are in
the SuiteSparse/lib folder. Building SuiteSparse takes a while. Might look
like it is hanging at some points... All you need to do at this point is run:
```bash
make
```
This should build the cython module.

To run the test scripts, you can either do:
```bash
pip install -e /path/to/setup.py
```
This will install the package in develop mode into the current pip environment.
Changes in source code will be reloaded when you restart the python kernel 
associated with this pip. 

Or, if you run multiple environments and want to use the package from there. You
should adjust your PYTHON_PATH environment variable, for example, in your
profile bash script:
```bash
export PYTHONPATH="/Users/ddb/git/pykat:/Users/ddb/git/finesse_development/finesse"
```

After doing either of the above you should be able to run the test
files simply by calling them as ```python testfile.py```

	
IGNORE, old build commands kept for reference:
    export LD_LIBRARY_PATH=./SuiteSparse/lib/
    cd ./GraphBLAS
	make library
	cp build/*.dylib ../lib/
