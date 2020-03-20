@ECHO OFF

python setup.py build_ext --compiler=mingw32 --build-lib .

PAUSE
