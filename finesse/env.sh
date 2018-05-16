#!/usr/bin/env bash

# Sets library include paths for the current session.
#
# This overcomes a limitation on some platforms whereby the packaging tool does not
# properly set the library include path, and import errors such as
# `ImportError: libklu.so.1: cannot open shared object file: No such file or directory`
# appear when running Finesse. 
#
# The suggested way to call this script is via `source`, such that environment
# variables are set in the current terminal session and not only for the rest of the
# execution of this script, e.g.
#
# $> source env.sh

# this script's directory (works even when script is called from other directories)
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# SuiteSparse library absolute path
SUITESPARSE_PATH="$DIR/finesse/SuiteSparse/lib"

# add the path only if it isn't already present
if [ -z "$LD_LIBRARY_PATH" ]; then
    # library path is empty; set path
    export LD_LIBRARY_PATH=$SUITESPARSE_PATH
elif [ -d "$SUITESPARSE_PATH" ] && ! echo "$LD_LIBRARY_PATH" | grep -E -q "(^|:)$SUITESPARSE_PATH($|:)"; then
    # path isn't already present; add path
    export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$SUITESPARSE_PATH
fi;