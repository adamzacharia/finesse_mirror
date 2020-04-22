"""Finesse autodoc routine for parser instructions.

This currently works for actions and components. Commands are not supported because the parser maps
them to lambda functions so there is not an obvious "canonical" object to use to generate the docs.
Commands should just be documented manually.

This module uses Sphinx's autodoc extension, but in a special way: it subclasses from
sphinx.ext.autodoc.ModuleLevelDocumenter but reimplements a handful of its methods in order to stop
numpydoc from hijacking the signature to fill in the documented object's parameters from the
docstring, which leads to the unwanted behaviour that the signature contains brackets in the wrong
place.

The autodoc class below defines a fake package called "katscript" which can be used to create
cross-references to components, etc., e.g. :ref:`~katscript.beam_splitter`.

Author: Sean Leavey
"""

from collections import defaultdict
from sphinx.ext.autodoc import ModuleLevelDocumenter
from numpydoc.docscrape import FunctionDoc, ClassDoc
from finesse.script import KatParser
from finesse.script.spec import KatSpec

__version__ = "0.1"


def _dynamic_import(name):
    """Dynamically import the specified class.

    https://stackoverflow.com/a/547867/2251982
    """
    components = name.split(".")
    mod = __import__(components[0])
    for comp in components[1:]:
        mod = getattr(mod, comp)
    return mod


def dedup_classes(clsdict):
    """Generate a dict of classes as keys and lists of names as values."""
    dedup_cmds = defaultdict(list)

    for cmpname in sorted(clsdict):
        cmpclass = clsdict[cmpname]

        if cmpclass is None:
            continue

        dedup_cmds[cmpclass].append(cmpname)

    return dedup_cmds


class ParserDocumenter(ModuleLevelDocumenter):
    """Sphinx autodocumeter that understands :class:`finesse.parse.KatParser` syntax.

    Note: this disables the hooks used by numpydoc to stop it from mangling the function signature
    and docstring. This is required because numpy assumes it is documenting a Python function and
    therefore that the arguments are contained in brackets. In kat-script the arguments are only
    optionally contained in brackets, and the name is always before the opening bracket.
    """

    objtype = "katscript"
    directivetype = "attribute"

    PARSER_CLASS = KatParser
    PARSER_SPEC = KatSpec

    # Compatibility setting with numpydoc's numpydoc_use_blockquotes.
    USE_BLOCKQUOTES = True

    # Token substitutions to make in the parser productions.
    TOKEN_REPLACEMENTS = {
        "LPAREN": "(",
        "RPAREN": ")",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._grammar = self.PARSER_CLASS().grammar
        self._class_doc = None
        self._init_doc = None

        if self.name not in self.available_instructions:
            raise ValueError(
                f"'{self.name}' is not an available parser instruction. Ensure it is listed in "
                f"{self.PARSER_CLASS.__module__}.{self.PARSER_CLASS.__name__}."
            )

    @property
    def available_components(self):
        return {
            cmpname: cmpclass
            for cmps in self.PARSER_SPEC.PRODUCTIONS["COMPONENT"]
            for cmpname, cmpclass in cmps.items()
        }

    @property
    def available_commands(self):
        return {
            cmdname: cmdclass
            for cmdname, cmdclass in self.PARSER_SPEC.PRODUCTIONS["COMMAND"].items()
        }

    @property
    def available_actions(self):
        return {
            aname: aclass
            for aname, aclass in self.PARSER_SPEC.PRODUCTIONS["ACTION"].items()
        }

    @property
    def available_instructions(self):
        return {
            **self.available_components,
            **self.available_commands,
            **self.available_actions,
        }

    @property
    def instruction_class(self):
        return self.available_instructions[self.name]

    @property
    def class_doc(self):
        if self._class_doc is None:
            self._class_doc = ClassDoc(self.instruction_class)
        return self._class_doc

    @property
    def init_doc(self):
        if self._init_doc is None:
            # Assume constructor is documented in the class docstring, as per numpydoc guidelines.
            self._init_doc = FunctionDoc(self.instruction_class)
        return self._init_doc

    @property
    def instruction_aliases(self):
        dedup = dedup_classes(self.available_instructions)
        return dedup[self.instruction_class]

    @property
    def productions(self):
        productions = defaultdict(list)
        for p in self._grammar.Productions:
            productions[p.name].append(p.prod)
        return productions

    def instructions(self, instype):
        """Get instructions of the specified type."""
        inslist = []

        for instruction in self.productions["instruction"]:
            if instype != instruction[0]:
                continue
            inslist.append(list(instruction[1:]))

        return inslist

    @property
    def instruction_type(self):
        if self.name in self.PARSER_SPEC.COMPONENT_NAMES:
            return "COMPONENT"
        elif self.name in self.PARSER_SPEC.COMMAND_NAMES:
            return "COMMAND"
        elif self.name in self.PARSER_SPEC.ACTION_NAMES:
            return "ACTION"
        else:
            raise ValueError(f"Unrecognised instruction type: '{self.name}'")

    @property
    def available_syntaxes(self):
        variations = []

        for syntax in self.instructions(self.instruction_type):
            required_params = []
            optional_params = []

            for count, (pname, ptype, pdoc) in enumerate(self.init_doc["Parameters"]):
                if count == 0 and pname == "name":
                    # Skip the first parameter if it's "name" because this is explicitly
                    # documented below.
                    continue
                if "optional" in ptype.lower():
                    optional_params.append(pname)
                else:
                    required_params.append(pname)

            prods = list(syntax)

            for index, prod in enumerate(prods):
                if prod in self.TOKEN_REPLACEMENTS:
                    prods[index] = self.TOKEN_REPLACEMENTS[prod]

            if prods[0] == "STRING":
                prods[0] = "name"

            pstr_req = " ".join(required_params)
            pstr_opt = " ".join(optional_params)

            pstr_bits = []
            if pstr_req:
                pstr_bits.append(pstr_req)
            if pstr_opt:
                pstr_bits.append(f"[ {pstr_opt} ]")

            prods[prods.index("params")] = " ".join(pstr_bits)

            rest = " ".join(prods)

            variations.append(f"{self.name} {rest}")

        return variations

    @classmethod
    def can_document_member(cls, member, membername, isattr, parent):
        return False

    def document_members(self, all_members=False):
        pass

    def process_doc(self, docstrings):
        # Stop extensions from preprocessing the docstrings.
        for docstringlines in docstrings:
            yield from docstringlines

    def _str_param_list(self, name, params):
        lines = []
        lines.append([f":{name}:"])
        lines.append([""])

        for pname, pdoc in params:
            lines.append([f"  **{pname}**"])
            if pdoc:
                if self.USE_BLOCKQUOTES:
                    lines.append([""])
                lines.append([f"    {pdoc}"])
            elif not pdoc:
                # Empty definition.
                lines.append([".."])
            lines.append([""])

        return lines

    def get_doc(self, ignore=1):
        required_params = []
        optional_params = []

        for pname, ptype, pdoc in self.init_doc["Parameters"]:
            # Join together lines of pdoc.
            if pdoc:
                pdoc = " ".join(pdoc)
            else:
                pdoc = None

            param = (pname, pdoc)
            if "optional" in ptype:
                optional_params.append(param)
            else:
                required_params.append(param)

        aliases = sorted(self.instruction_aliases, key=lambda cmp: (len(cmp), cmp))
        aliases.remove(self.name)

        lines = []

        # Add description.
        lines.append([" ".join(self.class_doc["Summary"])])
        lines.append([""])

        # Add available productions.
        lines.append([":Syntax:"])
        lines.append([""])
        lines.append(["::"])
        lines.append([""])

        for syntax in self.available_syntaxes:
            lines.append([f"  {syntax}"])

        lines.append([""])

        # Add parameters.
        if required_params:
            lines.extend(self._str_param_list("Required Parameters", required_params))
        if optional_params:
            lines.extend(self._str_param_list("Optional Parameters", optional_params))

        # Add aliases.
        if aliases:
            lines.append([":Aliases:"])
            lines.append([""])
            alias_list = ", ".join([f"``{alias}``" for alias in aliases])
            lines.append([f"  {alias_list}"])
            lines.append([""])

        # Add Python class.
        lines.append([":Corresponding Python Class:"])
        lines.append([""])
        lines.append(
            [
                f"  :class:`{self.instruction_class.__module__}.{self.instruction_class.__name__}`"
            ]
        )
        lines.append([""])

        return lines

    def format_name(self):
        # Ensure Python module is not added to name.
        return self.name

    def format_signature(self, **kwargs):
        return ""

    def resolve_name(self, modname, parents, path, base):
        # Needs something here for Documenter to generate output; this is also used for the index.
        return "katscript", [base]

    def import_object(self):
        return True


def setup(app):
    app.add_autodocumenter(ParserDocumenter)

    return {"version": __version__, "parallel_read_safe": True}
