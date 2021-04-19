"""Finesse Sphinx extension.

This provides the `kat:command`, `kat:element` and `kat:analysis` directives and indices
for use in the documentation to document and cross-reference KatScript instructions.

Loosely based on https://www.sphinx-doc.org/en/master/development/tutorials/recipe.html.

Author: Sean Leavey
"""

import abc
from collections import defaultdict
from inspect import getabsfile
from docutils.statemachine import ViewList
from sphinx import addnodes
from sphinx.directives import ObjectDescription
from sphinx.domains import Domain, Index
from sphinx.roles import XRefRole
from sphinx.util.nodes import make_refnode
from numpydoc.docscrape_sphinx import get_doc_object
from finesse.script.spec import KatSpec
from finesse.script.generator import KatSyntaxUnparser

__version__ = "0.6.0"

_SPEC = KatSpec()
_SYNTAXGEN = KatSyntaxUnparser()


def kat_syntax(adapter):
    """Build kat syntax string for `adapter`."""
    return _SYNTAXGEN.syntax(adapter)


class InstructionDirective(ObjectDescription, metaclass=abc.ABCMeta):
    """A custom directive that describes a KatScript instruction."""

    description = "Instruction"

    has_content = True
    required_arguments = 1

    # Compatibility setting with numpydoc's numpydoc_use_blockquotes.
    USE_BLOCKQUOTES = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        directive = self.arguments[0]
        try:
            self.adapter = _SPEC.directives[directive]
        except KeyError:
            raise ValueError(f"directive {directive} doesn't exist")

    @property
    def doc_obj(self):
        return get_doc_object(self.adapter.docobj_type)

    @property
    def other_aliases(self):
        aliases = set(self.adapter.aliases)
        aliases.remove(self.adapter.full_name)
        return aliases

    def generate_docstring(self):
        """Generate the docstring for the object.

        We could use numpydoc's mangle_docstrings for this, but that prints all sorts of
        extra stuff that we don't want like class method signatures, so instead we do it
        manually.

        We also have to build a list of source lines required by docutils' ViewList
        class manually, so that error messages reported by Sphinx can reference the
        correct bad lines. In reality, we don't bother finding the exact source lines
        for the parameters and instead just mark the file and line 1. This results in
        error messages like:

            thing.py:1: WARNING: py:class reference target not found: finesse.thing.MissingThing

        When in reality the reference to `finesse.thing.MissingThing` probably occurs on
        a later line of `locks.py`, not line 1. Figuring out source lines to match to
        generated reStructuredText would be tricky and probably not worth it for such a
        minor aspect of the documentation tooling.
        """
        # The source file and line mapping (used to report errors with the source text).
        source = getabsfile(self.adapter.call_signature_type)
        lines = []
        items = []

        def add_text(text, lineno=None):
            for i, line in enumerate(text.splitlines()):
                lines.append(line)

                if lineno is not None:
                    this_lineno = lineno + i
                else:
                    # The line number was not provided, so assume it's at the top of the
                    # file (not so nice, but meh).
                    this_lineno = 0

                items.append((source, this_lineno))

        def add_param_text(name, params):
            add_text(f":{name}:")
            add_text("\n")

            for pname, pdoc in params:
                add_text(f" ``{pname}``")
                add_text(" :")

                if pdoc:
                    if self.USE_BLOCKQUOTES:
                        add_text("\n")

                    add_text(f" {pdoc}")
                    add_text("\n")
                elif not pdoc:
                    # Empty definition.
                    add_text("..\n")

                add_text("\n")

        required_params = []
        optional_params = []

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

        other_aliases = sorted(self.other_aliases, key=lambda cmp: (len(cmp), cmp))

        # Add description.
        add_text(" ".join(self.doc_obj["Summary"]))
        add_text("\n\n")

        # Add syntax.
        add_text(f":Syntax: ``{kat_syntax(self.adapter)}``")
        # add_text("\n\n")

        # Add aliases.
        if other_aliases:
            alias_list = ", ".join([f"``{alias}``" for alias in other_aliases])
            add_text(f":Aliases: {alias_list}")
            # add_text("\n\n")

        # Add parameters.
        # if required_params or optional_params:
        #    add_text("**Parameters**:\n\n")
        if required_params:
            add_param_text("Required", required_params)
        if optional_params:
            add_param_text("Optional", optional_params)

        return lines, items

    def handle_signature(self, sig, signode):
        """Use the instruction name as the signature instead of what was written in
        directive."""
        sig = self.adapter.full_name
        signode += addnodes.desc_name(text=sig)
        return sig

    def add_target_and_index(self, name_cls, sig, signode):
        signode["ids"].append("instruction-" + sig)

        if "noindex" not in self.options:
            kat = self.env.get_domain("kat")
            # Add index entries for all aliases.
            for alias in self.adapter.aliases:
                kat.add_instruction(self, alias)

    def run(self):
        """Main content population method, called by docutils upon encountering the
        directive.

        Based on `ObjectDescription.run`.
        """
        lines, items = self.generate_docstring()
        view_list = ViewList(lines, items=items, parent=self.content.parent)

        # Prepend the generated documentation to the existing content, i.e. the content
        # that was written directly into the directive body.
        self.content = view_list + self.content

        if ":Aliases: `ad`" in view_list:
            print("-------------------------------------------------")
            print(view_list)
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

        # Generate the expected output, shown below, from the above using the first
        # letter of the recipe as a key to group thing.
        #
        # name, subtype, docname, anchor, extra, qualifier, description
        for name, dispname, typ, docname, anchor, _ in instructions:
            if typ != self.index_type:
                continue

            display_name = self.format_display_name(dispname)
            description = typ

            # The key is the index (in this case, the first character).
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
        "instructions": [],  # Object list.
    }

    def get_full_qualified_name(self, node):
        return "{}.{}".format("instruction", node.arguments[0])

    def get_objects(self):
        yield from self.data["instructions"]

    def resolve_xref(self, env, fromdocname, builder, typ, target, node, contnode):
        # Match the specified reference to an alias of the available kat script
        # directives.
        if typ == "command":
            match = [
                (docname, anchor)
                for name, sig, otyp, docname, anchor, prio in self.get_objects()
                if (otyp == "Command" and target in _SPEC.commands[sig].aliases)
            ]
        elif typ == "element":
            match = [
                (docname, anchor)
                for name, sig, otyp, docname, anchor, prio in self.get_objects()
                if (otyp == "Element" and target in _SPEC.elements[sig].aliases)
            ]
        elif typ == "analysis":
            match = [
                (docname, anchor)
                for name, sig, otyp, docname, anchor, prio in self.get_objects()
                if (otyp == "Analysis" and target in _SPEC.analyses[sig].aliases)
            ]
        else:
            match = []

        if len(match) > 0:
            todocname = match[0][0]
            targ = match[0][1]

            return make_refnode(builder, fromdocname, todocname, targ, contnode, targ)
        else:
            print(f"Did not find kat script instruction for xref '{target}'")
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

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
