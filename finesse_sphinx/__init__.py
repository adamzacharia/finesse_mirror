"""Finesse syntax reference documentation extension.

Based on https://www.sphinx-doc.org/en/master/development/tutorials/recipe.html.

Author: Sean Leavey
"""

import abc
from textwrap import indent
from collections import defaultdict
from collections.abc import Callable
from inspect import isclass
from docutils.statemachine import ViewList
from sphinx import addnodes
from sphinx.ext.autodoc import bool_option
from sphinx.directives import ObjectDescription
from sphinx.domains import Domain, Index
from sphinx.roles import XRefRole
from sphinx.util.nodes import make_refnode
from numpydoc.docscrape_sphinx import get_doc_object
from finesse.script.spec import KatSpec

__version__ = "0.3.0"


class InstructionDirective(ObjectDescription, metaclass=abc.ABCMeta):
    """A custom directive that describes a kat script instruction."""

    description = "Instruction"

    has_content = True
    required_arguments = 1
    option_spec = {
        "show_short_syntax": bool_option,
        "hide_namespace": bool_option,
    }

    spec = KatSpec()

    # Compatibility setting with numpydoc's numpydoc_use_blockquotes.
    USE_BLOCKQUOTES = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        instruction = self.arguments[0]
        pieces = instruction.split(".")

        assert (
            1 <= len(pieces) <= 2
        ), "Instruction must have either one or two parts, delimited by '.', e.g. 'laser' or 'model.lambda'."

        self.adapter = self.spec.namespace_field_spec(*pieces)

    @property
    def doc_obj(self):
        return get_doc_object(self.adapter.docstring_type)

    @property
    def aliases(self):
        names = set(self.adapter.names)
        names.remove(self.adapter.full_name)
        return names

    def _str_params(self, name, params):
        out = f":{name}:"
        out += "\n"

        for pname, pdoc in params:
            out += f"  **{pname}**\n"
            if pdoc:
                if self.USE_BLOCKQUOTES:
                    out += "\n"
                out += f"    {pdoc}\n"
            elif not pdoc:
                # Empty definition.
                out += "..\n"
            out += "\n"

        return out

    def generate_docstring(self):
        required_params = []
        optional_params = []

        show_full = "show_short_syntax" not in self.options
        show_namespace = "hide_namespace" not in self.options

        ptype = self.adapter.ptype

        for param_name, param_type, param_doc in self.doc_obj["Parameters"]:
            # Join together lines of pdoc.
            if param_doc:
                param_doc = " ".join(param_doc)
            else:
                param_doc = None

            param = param_name, param_doc

            if "optional" in param_type:
                optional_params.append(param)
            else:
                required_params.append(param)

        aliases = sorted(self.aliases, key=lambda cmp: (len(cmp), cmp))

        docstring = ""

        # Add description.
        docstring += " ".join(self.doc_obj["Summary"])
        docstring += "\n\n"

        # Add available productions.
        docstring += ":Syntax:"
        docstring += "\n\n"
        docstring += "::"
        docstring += "\n\n"
        docstring += indent(
            f"{self.adapter.syntax(full=show_full, add_namespace=show_namespace)}", "  "
        )
        docstring += "\n\n"

        # Add parameters.
        if required_params:
            docstring += self._str_params("Required Parameters", required_params)
        if optional_params:
            docstring += self._str_params("Optional Parameters", optional_params)

        # Add aliases.
        if aliases:
            docstring += ":Aliases:"
            docstring += "\n"
            alias_list = ", ".join([f"``{alias}``" for alias in aliases])
            docstring += indent(alias_list, "  ")
            docstring += "\n\n"

        # Add Python class.
        if isclass(ptype):
            docstring += ":Corresponding Python Class:"
            docstring += "\n\n"
            docstring += indent(
                f":py:class:`~{ptype.__module__}.{ptype.__name__}`", "  "
            )
            docstring += "\n\n"
        elif isinstance(ptype, Callable):  # For functions.
            docstring += ":Corresponding Python Function:"
            docstring += "\n\n"
            docstring += indent(
                f":py:meth:`~{ptype.__module__}.{ptype.__qualname__}`", "  "
            )
            docstring += "\n\n"
        elif isinstance(ptype, property):
            docstring += ":Corresponding Python Property:"
            docstring += "\n\n"
            docstring += indent(
                f":py:attr:`~{ptype.fget.__module__}.{ptype.fget.__qualname__}`", "  "
            )
            docstring += "\n\n"

        return docstring

    def handle_signature(self, sig, signode):
        sig = self.adapter.full_name
        signode += addnodes.desc_name(text=sig)
        return sig

    def add_target_and_index(self, name_cls, sig, signode):
        signode["ids"].append("instruction-" + sig)

        if "noindex" not in self.options:
            kat = self.env.get_domain("kat")
            kat.add_instruction(self, sig)

    def run(self):
        """Main content population method, called by docutils upon encountering the directive.

        Based on `ObjectDescription.run`.
        """
        docstring = self.generate_docstring()
        view_list = ViewList(docstring.splitlines(), source="")

        # Prepend the generated documentation to the existing content, i.e. the content that was
        # written directly into the directive body.
        self.content = view_list + self.content

        return super().run()


class CommandDirective(InstructionDirective):
    """A custom directive that describes a kat script command."""

    description = "Command"


class ElementDirective(InstructionDirective):
    """A custom directive that describes a kat script element."""

    description = "Element"


class AnalysisDirective(InstructionDirective):
    """A custom directive that describes a kat script analysis."""

    description = "Analysis"


class KatIndex(Index, metaclass=abc.ABCMeta):
    """A custom index that creates an instruction matrix."""

    index_type = None

    def generate(self, docnames=None):
        content = defaultdict(list)

        # Sort the list of instructions in alphabetical order.
        instructions = self.domain.get_objects()
        instructions = sorted(instructions, key=lambda instruction: instruction[0])

        # Generate the expected output, shown below, from the above using the first letter of the
        # recipe as a key to group thing.
        #
        # name, subtype, docname, anchor, extra, qualifier, description
        for name, dispname, typ, docname, anchor, _ in instructions:
            if typ != self.index_type:
                continue

            display_name = self.format_display_name(dispname)
            description = typ

            content[display_name[0].lower()].append(
                (display_name, 0, docname, anchor, docname, "", description)
            )

        # Convert the dict to the sorted list of tuples expected.
        content = sorted(content.items())

        return content, True

    def format_display_name(self, name):
        return name


class CommandIndex(KatIndex):
    """A custom index that creates a command matrix."""

    name = "commandindex"
    localname = "Command Index"
    shortname = "Command"
    index_type = "Command"

    def format_display_name(self, name):
        if name.startswith("model."):
            name = name[6:]
        return name


class ElementIndex(KatIndex):
    """A custom index that creates an element matrix."""

    name = "elementindex"
    localname = "Element Index"
    shortname = "Element"
    index_type = "Element"


class AnalysisIndex(KatIndex):
    """A custom index that creates an analysis matrix."""

    name = "analysisindex"
    localname = "Analysis Index"
    shortname = "Analysis"
    index_type = "Analysis"

    def format_display_name(self, name):
        if name.startswith("analysis."):
            name = name[9:]
        return name


class KatDomain(Domain):

    name = "kat"
    label = "Kat Domain"
    roles = {
        "command": XRefRole(),
        "element": XRefRole(),
        "analysis": XRefRole(),
    }
    directives = {
        "command": CommandDirective,
        "element": ElementDirective,
        "analysis": AnalysisDirective,
    }
    indices = {
        CommandIndex,
        ElementIndex,
        AnalysisIndex,
    }
    initial_data = {
        "instructions": [],  # object list
    }

    def get_full_qualified_name(self, node):
        return "{}.{}".format("instruction", node.arguments[0])

    def get_objects(self):
        yield from self.data["instructions"]

    def resolve_xref(self, env, fromdocname, builder, typ, target, node, contnode):
        if typ == "command":
            match = [
                (docname, anchor)
                for name, sig, otyp, docname, anchor, prio in self.get_objects()
                if (otyp == "Command" and sig == target)
            ]
        elif typ == "element":
            match = [
                (docname, anchor)
                for name, sig, otyp, docname, anchor, prio in self.get_objects()
                if (otyp == "Element" and sig == target)
            ]
        elif typ == "analysis":
            match = [
                (docname, anchor)
                for name, sig, otyp, docname, anchor, prio in self.get_objects()
                if (otyp == "Analysis" and sig == target)
            ]
        else:
            match = []

        if len(match) > 0:
            todocname = match[0][0]
            targ = match[0][1]

            return make_refnode(builder, fromdocname, todocname, targ, contnode, targ)
        else:
            print("Did not find kat script instruction xref")
            return None

    def add_instruction(self, instruction, signature):
        """Add a new instruction to the domain."""
        name = "{}.{}".format("instruction", signature)
        anchor = "instruction-{}".format(signature)

        # name, dispname, type, docname, anchor, priority
        self.data["instructions"].append(
            (name, signature, instruction.description, self.env.docname, anchor, 0)
        )


def setup(app):
    app.add_domain(KatDomain)

    # Hack: no anchors are registered automatically for indexes. This is fixed in Sphinx 3.
    # See https://github.com/sphinx-doc/sphinx/issues/3106.
    #
    # Once fixed, change references to these indices back from e.g. :ref:`command <commandindex>`
    # to :ref:`command <kat-commandindex>`.
    from sphinx.domains.std import StandardDomain

    StandardDomain.initial_data["labels"]["commandindex"] = (
        "kat-commandindex",
        "",
        CommandIndex.localname,
    )
    StandardDomain.initial_data["labels"]["elementindex"] = (
        "kat-elementindex",
        "",
        ElementIndex.localname,
    )
    StandardDomain.initial_data["labels"]["analysisindex"] = (
        "kat-analysisindex",
        "",
        AnalysisIndex.localname,
    )

    StandardDomain.initial_data["anonlabels"]["commandindex"] = ("kat-commandindex", "")
    StandardDomain.initial_data["anonlabels"]["elementindex"] = ("kat-elementindex", "")
    StandardDomain.initial_data["anonlabels"]["analysisindex"] = (
        "kat-analysisindex",
        "",
    )

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
