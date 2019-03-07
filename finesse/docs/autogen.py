"""
Script to generate documentation pages for functions, class methods and
attributes, recursively, for all .rst files in the API documentation.

Author: Samuel Rowlinson
"""

import os
import inspect
from subprocess import Popen

def recurse(file, pre):
    if file.endswith(".rst") or "generated" in file:
        return

    if not pre.endswith('/'):
        pre += '/'

    Popen("sphinx-autogen *.rst", shell=True, cwd=pre+file)

    for sub_file in os.listdir(pre + file):
        recurse(sub_file, pre + file)

def run():
    filename = inspect.getframeinfo(inspect.currentframe()).filename
    path = os.path.dirname(os.path.abspath(filename)) + "/source/api"

    Popen("sphinx-autogen *.rst", shell=True, cwd=path)

    for file in os.listdir(path):
        recurse(file, path)

run()
