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

from inspect import isclass
from functools import lru_cache
from collections.abc import Callable
from sphinx.ext.autodoc import ModuleLevelDocumenter, bool_option
from numpydoc.docscrape_sphinx import get_doc_object
from finesse.script.spec import KatSpec

__version__ = "0.2.0"


class ParserDocumenter(ModuleLevelDocumenter):
    """Sphinx autodocumeter that understands :class:`finesse.parse.KatParser` syntax.

    Note: this disables the hooks used by numpydoc to stop it from mangling the function signature
    and docstring. This is required because numpy assumes it is documenting a Python function and
    therefore that the arguments are contained in brackets. In kat-script the arguments are only
    optionally contained in brackets, and the name is always before the opening bracket.
    """

    objtype = "katscript"
    directivetype = "attribute"

    option_spec = {
        "show_full_syntax": bool_option,
        "show_namespace": bool_option,
    }

    spec = KatSpec()

    # Compatibility setting with numpydoc's numpydoc_use_blockquotes.
    USE_BLOCKQUOTES = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._class_doc = None
        self._init_doc = None

        pieces = self.name.split(".")

        assert (
            1 <= len(pieces) <= 2
        ), "Name must have either one or two parts, delimited by '.', e.g. 'laser' or 'model.lambda'."

        if len(pieces) == 1:
            # This is a variable field adapter, so the field is empty.
            pieces.append(None)

        self.namespace, self.field = pieces

        if self.namespace not in self.spec.namespaces or (
            self.field is not None
            and self.spec.resolve_namespace(self.field) != self.namespace
        ):
            raise ValueError(
                f"'{self.name}' is not a supported parser instruction. Ensure it is listed in "
                f"{self.spec.__module__}.{self.spec.__class__.__name__}."
            )

    @property
    @lru_cache(maxsize=None)
    def adapter(self):
        return self.spec.namespace_field_spec(self.namespace, self.field)

    @property
    def doc_obj(self):
        return get_doc_object(self.adapter.docstring_type)

    @property
    def aliases(self):
        names = set(self.adapter.names)

        # Fixed field adapters define their field names as aliases, whereas variable field adapters
        # define their namespaces as aliases.
        if self.namespace in self.spec.fixed_field_adapters:
            current_name = self.field
        else:
            current_name = self.namespace

        # Remove the current name.
        try:
            names.remove(current_name)
        except KeyError:
            pass

        return names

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

        show_full = True if self.options.show_full_syntax else False
        show_namespace = True if self.options.show_namespace else False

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

        lines = []

        # Add description.
        lines.append([" ".join(self.doc_obj["Summary"])])
        lines.append([""])

        # Add available productions.
        lines.append([":Syntax:"])
        lines.append([""])
        lines.append(["::"])
        lines.append([""])
        lines.append(
            [f"  {self.adapter.syntax(full=show_full, add_namespace=show_namespace)}"]
        )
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
        if isclass(ptype):
            lines.append([":Corresponding Python Class:"])
            lines.append([""])
            lines.append([f"  :class:`{ptype.__module__}.{ptype.__name__}`"])
            lines.append([""])
        elif isinstance(ptype, Callable):  # For functions.
            lines.append([":Corresponding Python Function:"])
            lines.append([""])
            lines.append([f"  :meth:`{ptype.__module__}.{ptype.__qualname__}`"])
            lines.append([""])
        elif isinstance(ptype, property):
            lines.append([":Corresponding Python Property:"])
            lines.append([""])
            lines.append(
                [f"  :attr:`{ptype.fget.__module__}.{ptype.fget.__qualname__}`"]
            )
            lines.append([""])

        return lines

    def format_name(self):
        # Ensure Python module is not added to name.
        return self.name

    def format_signature(self, **kwargs):
        # Don't add a signature.
        return ""

    def add_directive_header(self, sig):
        """Add the directive header and options to the generated content.

        This is the same as :class:`Documenter.add_directive_header` except we don't add a module
        property (so that commands aren't prefixed with `katscript.`).
        """
        domain = getattr(self, "domain", "py")
        directive = getattr(self, "directivetype", self.objtype)
        name = self.format_name()
        sourcename = self.get_sourcename()

        # One signature per line, indented by column.
        prefix = ".. %s:%s:: " % (domain, directive)
        for i, sig_line in enumerate(sig.split("\n")):
            self.add_line("%s%s%s" % (prefix, name, sig_line), sourcename)
            if i == 0:
                prefix = " " * len(prefix)

        if self.options.noindex:
            self.add_line("   :noindex:", sourcename)

    def resolve_name(self, modname, parents, path, base):
        # Needs something here for Documenter to generate output; this is also used for the index.
        return "katscript", [base]

    def import_object(self):
        return True


def setup(app):
    app.add_autodocumenter(ParserDocumenter)

    return {"version": __version__, "parallel_read_safe": True}
