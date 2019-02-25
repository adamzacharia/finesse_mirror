# pylint: disable = invalid-name, missing-docstring

"""
Script to check for missing function, class and class method
documentation in the source/api documentation files.

Author: Samuel Rowlinson
"""

import os
import finesse

class _parsed_docs(object):
    def __init__(self):
        self.classes = []
        self.class_methods = {}
        self.functions = []

def iterate_class_methods(file, classes):
    classes_w_methods = {}
    class_docs = []
    for i, tup in enumerate(classes):
        # if class is private, move on
        if tup[3]: continue
        file.seek(tup[0])
        classes_w_methods[tup[1]] = set()
        if tup[0] == classes[-1][0]: allclass = file.read()
        else: allclass = file.read(classes[i+1][0] - tup[0])
        classes_splitlines = list(iter(allclass.splitlines()))
        for j, cline in enumerate(classes_splitlines):
            stripped = cline.lstrip()
            if not j:
                class_docs.append((tup[1], (stripped.startswith("\"\"\"") or
                                            stripped.startswith("r\"\"\""))))
            # only grab methods within one level of indentation (class methods)
            if stripped.startswith("def") and len(cline) - len(stripped) == 4:
                meth_name = (stripped.split(' ')[1]).split('(')[0]
                is_property = classes_splitlines[j-1].lstrip().startswith("@property")
                # grab only public methods - don't add __init__ if class is abstract
                if (not meth_name.startswith('_') or
                        (meth_name == "__init__" and not tup[2])):
                    # does the method have docstrings
                    if (classes_splitlines[j+1].lstrip().startswith("\"\"\"") or
                            classes_splitlines[j+1].lstrip().startswith("r\"\"\"")):
                        classes_w_methods[tup[1]].add((meth_name, True, is_property))
                    else:
                        # protect against class properties being added twice
                        if not (meth_name, True, True) in classes_w_methods[tup[1]]:
                            classes_w_methods[tup[1]].add((meth_name, False, is_property))
    return class_docs, classes_w_methods

def iterate_functions(file, functions):
    funcs = []
    for (spos, name) in functions:
        file.seek(spos)
        docline = file.readline()
        if not name.startswith('_'):
            funcs.append((name, (docline.lstrip().startswith("\"\"\"") or
                                 docline.lstrip().startswith("r\"\"\""))))
    return funcs

def classes_methods_in(file):
    classes = [] # holds tuples of (streampos, class_name, is_abstract, is_private)
    functions = [] # holds tuples of (streampos, function_name)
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
                name_base = (line.split(' ')[1]).split('(')
                classes.append(
                    (f.tell(), name_base[0], "ABC" in name_base[1], name_base[0].startswith('_'))
                )
            # check for free function docstrings
            elif line.startswith("def") and not in_mod_docstrings:
                name = (line.split(' ')[1]).split('(')[0]
                functions.append((f.tell(), name))
            line = f.readline()
        pd = _parsed_docs()
        pd.classes, pd.class_methods = iterate_class_methods(f, classes)
        pd.functions = iterate_functions(f, functions)
    return pd

def inform_on_functions(file, functions, all_docfile):
    all_documented = True
    for func in functions:
        function_name = func[0]
        func_has_ds = func[1]
        if not function_name in all_docfile:
            if not func_has_ds:
                print(
                    "\x1b[0;31;40m" +
                    "Function: {} not documented in file: {}"
                    .format(function_name, file) +
                    "\x1b[0m"
                )
            else:
                print(
                    "Function: {} not documented in file: {}"
                    .format(function_name, file)
                )
            all_documented = False
        else:
            if not func_has_ds:
                print(
                    "\x1b[0;33;40m" +
                    "Function: {} included in documentation but has no docstrings"
                    .format(function_name) +
                    "\x1b[0m"
                )
            all_documented = False
    return all_documented

def inform_on_classes(file, classes, all_docfile):
    all_documented = True
    for class_i in classes:
        class_name = class_i[0]
        class_has_ds = class_i[1]
        if not class_name in all_docfile:
            if not class_has_ds:
                print(
                    "\x1b[0;31;40m" +
                    "Class: {} not documented in file: {}"
                    .format(class_name, file) +
                    "\x1b[0m"
                )
            else:
                print(
                    "Class: {} not documented in file: {}"
                    .format(class_name, file)
                )
            all_documented = False
        else:
            if not class_has_ds:
                print(
                    "\x1b[0;33;40m" +
                    "Class: {} included in documentation but has no docstrings"
                    .format(class_name) +
                    "\x1b[0m"
                )
            all_documented = False
    return all_documented

def inform_on_class_methods(file, class_methods, all_docfile):
    all_documented = True
    for class_name, methods in class_methods.items():
        for tup in methods:
            method = tup[0]
            has_docstrings = tup[1]
            pre = "Property" if tup[2] else "Method"
            if not class_name + "." + method in all_docfile:
                if not has_docstrings:
                    print(
                        "\x1b[0;31;40m" +
                        "{} {}.{} not documented in file: {}"
                        .format(pre, class_name, method, file) +
                        "\x1b[0m"
                    )
                else:
                    print(
                        "{} {}.{} not documented in file: {}"
                        .format(pre, class_name, method, file)
                    )
                all_documented = False
            else:
                if not has_docstrings:
                    print(
                        "\x1b[0;33;40m" +
                        "{} {}.{} included in documentation but has no docstrings"
                        .format(pre, class_name, method) +
                        "\x1b[0m"
                    )
                    all_documented = False
    return all_documented

def check_doc_file(file, parsed_docs):
    all_documented = True
    if not os.path.isfile(file):
        print("\x1b[0;30;41mNo documentation file: {} present\x1b[0m".format(file))
        return False
    with open(file) as f:
        # if documentation files get too long then replace with looping
        # over the lines in the file instead
        all_docfile = f.read()
        # first check functions, then classes and finally class methods
        all_functions_doc = inform_on_functions(f.name, parsed_docs.functions, all_docfile)
        all_classes_doc = inform_on_classes(f.name, parsed_docs.classes, all_docfile)
        all_methods_doc = inform_on_class_methods(f.name, parsed_docs.class_methods, all_docfile)
        all_documented = all([all_functions_doc, all_classes_doc, all_methods_doc])
    return all_documented

def check_single(src_file, doc_file):
    pd = classes_methods_in(src_file)
    if not check_doc_file(doc_file, pd): print('')

def recurse_check(file, pre_path=""):
    if file.endswith(".py") and file != "__init__.py":
        check_single(
            os.path.abspath(finesse.__file__.replace("__init__.py", pre_path + file)),
            os.path.abspath(
                "source/api{0}finesse.{1}{2}.rst".format(
                    '/' + pre_path if pre_path else '/',
                    pre_path.split('/')[0] + '.' if pre_path else '',
                    file.split('.')[0]
                )
            )
        )
    elif not '.' in file and not file.startswith('_'):
        for sub_file in os.listdir(finesse.__file__.replace("__init__.py", pre_path + file + '/')):
            recurse_check(sub_file, pre_path + file + '/')

def check_all():
    for file in os.listdir(finesse.__file__.replace("__init__.py", '')):
        recurse_check(file)

print("Key")
print("---")
print("\tLines highlighted \x1b[0;30;41min this style\x1b[0m indicate a non-existent documentation file.")
print("\tClass-methods highlighted in \x1b[0;31;40mred\x1b[0m do not have docstrings and are "
      "not included in their associated documentation file.")
print("\tClass-methods highlighted in \x1b[0;33;40myellow\x1b[0m do not have docstrings but are "
      "included in the documentation.")
print("\tClass-methods highlighted in white have docstrings but are not "
      "included in their associated documentation file.\n")
print("-------------------------------------------------\n")
check_all()
