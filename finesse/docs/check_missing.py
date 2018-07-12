"""
Script to check for missing class method documentation in
the source/api documentation files.

Author: Samuel Rowlinson
"""

import os
import finesse

def classes_methods_in(file):
    classes = [] # holds tuples of (streampos, class name)
    classes_w_methods = {}
    with open(file) as f:
        line = f.readline()
        in_mod_docstrings = False
        while line:
            if line.startswith("\"\"\"") and not in_mod_docstrings:
                in_mod_docstrings = True
            elif line.startswith("\"\"\"") and in_mod_docstrings:
                in_mod_docstrings = False
            # don't consider any "class" string found in docstrings
            if line.startswith("class") and not in_mod_docstrings:
                class_name = (line.split(' ')[1]).split('(')[0]
                classes.append((f.tell(), class_name))
            line = f.readline()
        f.seek(0)
        final_class_pos = classes[-1][0]
        for i, tup in enumerate(classes):
            f.seek(tup[0])
            classes_w_methods[tup[1]] = set()
            if tup[0] == final_class_pos:
                allclass = f.read()
            else:
                allclass = f.read(classes[i+1][0] - tup[0])
            for cline in list(iter(allclass.splitlines())):
                stripped = cline.lstrip()
                # only grab methods within one level of indentation (class methods)
                if stripped.startswith("def") and len(cline) - len(stripped) == 4:
                    meth_name = (stripped.split(' ')[1]).split('(')[0]
                    # grab only public methods
                    if not meth_name.startswith('_') or meth_name == "__init__":
                        classes_w_methods[tup[1]].add(meth_name)
    return classes_w_methods

def check_doc_file(file, cmap):
    all_documented = True
    with open(file) as f:
        # if documentation files get too long then replace with looping
        # over the lines in the file instead
        all_docfile = f.read()
        for class_name, class_methods in cmap.items():
            for method in class_methods:
                if not class_name + "." + method in all_docfile:
                    print(
                        "{}.{} not documented in file: {}".format(class_name, method, file)
                    )
                    all_documented = False
    return all_documented

def check():
    for file in os.listdir(finesse.__file__.replace("__init__.py", '')):
        if file.endswith(".py") and file != "__init__.py":
            classes_methods = classes_methods_in(
                os.path.abspath(finesse.__file__.replace("__init__.py", file))
            )
            docfile = os.path.abspath("source/api/finesse."+file.split('.')[0]+".rst")
            if not check_doc_file(docfile, classes_methods): print("\n")
        elif not '.' in file and (file != "SuiteSparse" or file != "__pycache__"): # sub-module
            for sub_file in os.listdir(finesse.__file__.replace("__init__.py", file+'/')):
                if sub_file.endswith(".py") and sub_file != "__init__.py":
                    classes_methods_ = classes_methods_in(
                        os.path.abspath(finesse.__file__.replace("__init__.py", file+'/'+sub_file))
                    )
                    docfile_ = os.path.abspath(
                        "source/api/"+file+"/finesse."+file+'.'+sub_file.split('.')[0]+".rst"
                    )
                    if not check_doc_file(docfile_, classes_methods_): print("\n")

check()
