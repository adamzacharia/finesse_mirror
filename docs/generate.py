"""
Script to generate documentation pages from the Finesse source code.

Author: Samuel Rowlinson
"""

import os
from copy import deepcopy
from collections import namedtuple
import itertools
import finesse

ClassInfo = namedtuple("ClassInfo", "name is_enum is_abstract is_private streampos")
FunctionInfo = namedtuple("FunctionInfo", "name is_private streampos")
MethodInfo = namedtuple("MethodInfo", "owner name is_property is_private is_constructor streampos")

class SourceFileInfo(object):
    def __init__(self):
        self.classes = []
        self.class_methods = {}
        self.functions = []

def parse_methods(classes, file):
    methods = {}
    for i, class_info in enumerate(classes):
        if class_info.is_enum: continue

        file.seek(class_info.streampos)
        methods[class_info.name] = []

        if class_info.streampos == classes[-1].streampos:
            allclass = file.read()
        else:
            allclass = file.read(classes[i + 1].streampos - class_info.streampos)

        class_lines = list(iter(allclass.splitlines()))

        for j, line in enumerate(class_lines):
            stripped_line = line.strip()

            if stripped_line.startswith("def") and len(line) - len(stripped_line) == 4:
                method_name = (stripped_line.split(' ')[1]).split('(')[0]
                is_property = class_lines[j - 1].lstrip().startswith("@property")
                is_constructor = method_name == "__init__"
                is_private = method_name.startswith('_') and not is_constructor

                methods[class_info.name].append(MethodInfo(
                    owner=class_info.name,
                    name=method_name,
                    is_property=is_property,
                    is_private=is_private,
                    is_constructor=is_constructor,
                    streampos=file.tell()
                ))

    return methods


def parse(file):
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
                classes.append(ClassInfo(
                    name=name_base[0].split(':')[0],
                    is_enum="Enum" in name_base[1] if len(name_base) > 1 else False,
                    is_abstract="ABC" in name_base[1] if len(name_base) > 1 else False,
                    is_private=name_base[0].startswith('_'),
                    streampos=f.tell()
                ))

            # check for free function docstrings
            elif line.startswith("def") and not in_mod_docstrings:
                name = (line.split(' ')[1]).split('(')[0]
                functions.append(FunctionInfo(
                    name=name,
                    is_private=name.startswith('_'),
                    streampos=f.tell()
                ))

            line = f.readline()

        sfi = SourceFileInfo()
        sfi.classes = classes
        sfi.class_methods = parse_methods(classes, f)
        sfi.functions = functions

    return sfi

def make_subdirs(doc_file):
    source_dir_idx = doc_file.index("source/api")
    const_pre_path = doc_file[:source_dir_idx]
    from_source_path = doc_file[source_dir_idx:]

    accumulated_path = ""
    subdirs = from_source_path.split('/')
    filename = subdirs[-1]
    if "version" in filename or "test" in filename or "__main__" in filename:
        return -1

    for dirname in subdirs[-1]:
        full_dirname = os.path.join(os.path.join(const_pre_path, accumulated_path), dirname)
        if not os.path.isdir(full_dirname):
            os.mkdir(full_dirname)
        accumulated_path = os.path.join(accumulated_path, dirname)

    return 0

def properties_section(properties, class_name):
    properties_str = ""
    if properties:
        properties_str += """
Properties
==========

.. autosummary::
    :toctree: generated/

        """
        for prop in properties:
            properties_str += f"\n\t{class_name}.{prop}"

    return properties_str

def methods_section(methods, constructor, class_name):
    methods_str = ""
    if methods or constructor is not None:
        methods_str += """
Methods
=======

.. autosummary::
    :toctree: generated/

        """

        if constructor is not None:
            methods_str += f"\n\t{class_name}.{constructor}"

        for meth in methods:
            methods_str += f"\n\t{class_name}.{meth}"

    return methods_str

def functions_section(functions):
    functions_str = ""
    if functions:
        functions_str += """
Functions
=========

.. autosummary::
    :toctree: generated/

        """
        for func in functions:
            functions_str += f"\n\t{func}"

    return functions_str

def make_docfile_contents(module_name, class_str, properties_str, methods_str, functions_str):
    header_thing = ''.join(['=' for _ in range(len('``'+module_name+'``'))])
    contents = f"""{header_thing}
``{module_name}``
{header_thing}

.. automodule:: {module_name}

.. currentmodule:: {module_name}

{class_str}

{properties_str}

{methods_str}

{functions_str}
    """

    return contents

def generate_doc_file(doc_file, sfi):
    exists = os.path.isfile(doc_file)

    class_names = [ci.name for ci in sfi.classes if not ci.is_private]

    if len(class_names) > 1:
        leading_dir, fname = os.path.split(doc_file)
        new_dirname = fname.split('.')[-2]

        full_new_dirname = os.path.join(leading_dir, new_dirname)
        if not os.path.isdir(full_new_dirname):
            os.mkdir(full_new_dirname)

        for classname in class_names:

            sfi_for_class = SourceFileInfo()
            sfi_for_class.classes = [c for c in sfi.classes if c.name == classname]
            assert(len(sfi_for_class.classes) == 1)
            sfi_for_class.class_methods = sfi.class_methods.copy()

            generate_doc_file(os.path.join(leading_dir, fname), sfi_for_class)

        class_str = f"""
Classes
=======

.. autosummary::
    :toctree: {new_dirname}/

        """
        for classname in class_names:
            class_str += f"\n\t{classname}"

        properties = []
        methods = []
        constructor = None
        class_name = None

    else:
        class_str = ""
        if not class_names:
            class_name = None
            properties = []
            methods = []
            constructor = None
        else:
            class_name = class_names[0]
            class_str = f"""
Overview
========

.. autoclass:: {class_name}
            """

            if class_name in sfi.class_methods:
                all_public_methods = [m for m in sfi.class_methods[class_name]
                                      if not m.is_private]
                properties = [m.name for m in all_public_methods if m.is_property]
                methods = [m.name for m in all_public_methods
                           if not m.is_property and not m.is_constructor]
                constructors = [m.name for m in all_public_methods if m.is_constructor]
                if constructors: constructor = constructors[0]
                else: constructor = None
            else:
                properties = []
                methods = []
                constructors = []
                constructor = None

    # TODO read in the file and check for mismatches between its contents and sfi
    if exists: return

    # make each sub-directory if they don't exist already
    if make_subdirs(doc_file) == -1: return

    # get the function names of the source file
    functions = [f.name for f in sfi.functions if not f.is_private]

    # generate properties section
    properties_str = properties_section(properties, class_name)
    # generate methods section
    methods_str = methods_section(methods, constructor, class_name)
    # generate functions section
    functions_str = functions_section(functions)

    module_name = (os.path.split(doc_file)[1]).replace(".rst", '')
    contents = make_docfile_contents(
        module_name, class_str, properties_str, methods_str, functions_str
    )

    with open(doc_file, 'w+') as f:
        f.write(contents.strip())

def recursive_generate(file, pre_path=""):
    if file.endswith(".py") and file != "__init__.py":
        src_file = os.path.abspath(finesse.__file__.replace("__init__.py", pre_path + file))
        sfi = parse(src_file)

        filename = file.split('.')[0]
        doc_real_path = os.path.dirname(os.path.realpath(__file__))
        #src_to_doc_path = doc_real_path + f"/source/api/{pre_path}{filename}"
        this_doc_file = doc_real_path + "/source/api{0}finesse.{1}{2}.rst".format(
            '/' + pre_path if pre_path else '/',
            pre_path.replace('/', '.') if pre_path else '',
            filename
        )

        generate_doc_file(this_doc_file, sfi)
    elif not '.' in file and not file.startswith('_'):
        for sub_file in os.listdir(finesse.__file__.replace("__init__.py", pre_path + file + '/')):
            recursive_generate(sub_file, pre_path + file + '/')

def run():
    for file in os.listdir(finesse.__file__.replace("__init__.py", '')):
        recursive_generate(file)

if __name__ == "__main__":
    run()
