#!/bin/bash

# get working directory
CWD=`pwd`

# Install numpy (required for tests)
conda install pip numpy requests -y

# update finessetest repo
cd $FINESSE_TEST_DIR
git pull
cd $CWD
ln -s $FINESSE_TEST_DIR legacy_test

# Make mytest program
PYTEST="${CWD}/legacy_test/test3.py"
MYTEST="${CWD}/mytest"

echo "#!/bin/bash" > $MYTEST
echo python $PYTEST '$1' "${HOST}${PRE}upload/test/"'$BEST_TEST_NUMBER'>> $MYTEST
chmod +x $MYTEST

echo "Current Directory Structure"
ls -la
