@ECHO OFF

python setup.py build_ext -j %NUMBER_OF_PROCESSORS% --inplace --compiler=mingw32 --build-lib .

PAUSE
