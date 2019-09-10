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
                functions.append((f.tell(), name))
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

def generate_doc_file(doc_file, sfi):
    # TODO also need to check if each directory level of doc_file exists and
    #      create the necessary folders if not

    exists = os.path.isfile(doc_file)

    if exists: return

    class_names = [ci.name for ci in sfi.classes if not ci.is_private]

    if len(class_names) > 1:
        # TODO: split off into its own file in corresponding sub-directory
        return
    else:
        if not class_names: class_name = None
        else: class_name = class_names[0]

    if class_name in sfi.class_methods:
        all_public_methods = [m for m in sfi.class_methods[class_name] if not m.is_private]
        properties = [m.name for m in all_public_methods if m.is_property]
        methods = [m.name for m in all_public_methods if not m.is_property and not m.is_constructor]
        constructors = [m.name for m in all_public_methods if m.is_constructor]
        if constructors: constructor = constructors[0]
        else: constructor = None
    else:
        properties = []
        methods = []
        constructors = []
        constructor = None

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

    methods_str = ""
    if methods or constructors:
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

    module_name = (doc_file.split('/')[-1]).replace(".rst", '')
    header_thing = ''.join(['=' for _ in range(len('``'+module_name+'``'))])
    contents = f"""{header_thing}
``{module_name}``
{header_thing}

.. automodule:: {module_name}

.. currentmodule:: {module_name}

Overview
========

.. autoclass:: {class_name}

{properties_str}

{methods_str}
    """

    with open(doc_file, 'w+') as f:
        f.write(contents.strip())

def recursive_generate(file, pre_path=""):
    if file.endswith(".py") and file != "__init__.py":
        src_file = os.path.abspath(finesse.__file__.replace("__init__.py", pre_path + file))
        sfi = parse(src_file)

        doc_real_path = os.path.dirname(os.path.realpath(__file__))
        src_to_doc_path = doc_real_path + f"/source/api/{pre_path + '/' if pre_path else ''}{file.split('.')[0]}"
        this_doc_file = doc_real_path + "/source/api{0}finesse.{1}{2}.rst".format(
            '/' + pre_path if pre_path else '/',
            pre_path.split('/')[0] + '.' if pre_path else '',
            file.split('.')[0]
        )
        # check whether the documentation for the corresponding
        # source file is split into its own sub-directory
        if os.path.isdir(src_to_doc_path):
            sub_doc_files = [this_doc_file]
            for sub_file in os.listdir(src_to_doc_path):
                if sub_file.endswith(".rst"):
                    sub_doc_files.append(src_to_doc_path + '/' + sub_file)
            #check_multiple(src_file, sub_doc_files, src_to_doc_path)
        else:
            generate_doc_file(this_doc_file, sfi)
            #check_single(src_file, this_doc_file)
    elif not '.' in file and not file.startswith('_'):
        for sub_file in os.listdir(finesse.__file__.replace("__init__.py", pre_path + file + '/')):
            recursive_generate(sub_file, pre_path + file + '/')

if __name__ == "__main__":
    for file in os.listdir(finesse.__file__.replace("__init__.py", '')):
        recursive_generate(file)
