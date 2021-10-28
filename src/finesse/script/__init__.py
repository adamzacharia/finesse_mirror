"""Parsing and unparsing of Finesse kat files and models."""

import inspect
import textwrap

from finesse_numpydoc import ClassDoc
from ..utilities import opened_file


def parse(text, model=None, spec=None):
    """Parse kat script into a model.

    Parameters
    ----------
    text : str
        The kat script to parse.

    model : :class:`.Model`, optional
        The Finesse model to add the parsed objects to. Defaults to a new, empty model.

    spec : :class:`.spec.BaseSpec`, optional
        The language specification to use. Defaults to :class:`.spec.KatSpec`.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    from .compiler import KatCompiler

    compiler = KatCompiler(spec=spec)
    return compiler.compile(text, model=model)


def parse_file(path, model=None, spec=None):
    """Parse kat script from a file into a model.

    Parameters
    ----------
    path : str or :py:class:`io.FileIO`
        The path or file object to read kat script from. If an open file object is
        passed, it will be read from and left open. If a path is passed, it will be
        opened, read from, then closed.

    model : :class:`.Model`, optional
        The Finesse model to add the parsed objects to. Defaults to a new, empty model.

    spec : :class:`.spec.BaseSpec`, optional
        The language specification to use. Defaults to :class:`.spec.KatSpec`.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    from .compiler import KatCompiler

    compiler = KatCompiler(spec=spec)
    with opened_file(path, "r") as fobj:
        return compiler.compile_file(fobj, model=model)


def parse_legacy(text, model=None, ignored_blocks=None):
    """Parse kat script into a model.

    Parameters
    ----------
    text : str
        The kat script to parse.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    ignored_blocks : list, optional
        A list of names of ``FTBLOCK`` sections in the kat code to leave out of the
        model; defaults to empty list.

    Returns
    -------
    :class:`.Model`
        The parsed model.

    Raises
    ------
    NotImplementedError
        If `model` contains any non-default elements. Parsing into existing models is
        unsupported.
    """
    from .legacy import KatParser

    if model:
        # Newly-created models contain an fsig, so we need to account for that
        if len(model.elements) > 1:
            raise NotImplementedError(
                "Legacy parsing of extra commands with an existing model is "
                "unsupported. Please switch to the new syntax, or only call "
                "'parse_legacy' on a complete kat file."
            )
    parser = KatParser()
    return parser.parse(text, model=model, ignored_blocks=ignored_blocks)


def parse_legacy_file(path, model=None, ignored_blocks=None):
    """Parse kat script from a file into a model.

    Parameters
    ----------
    path : str or :py:class:`io.FileIO`
        The path or file object to read kat script from. If an open file object is
        passed, it will be read from and left open. If a path is passed, it will be
        opened, read from, then closed.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    ignored_blocks : list, optional
        A list of names of ``FTBLOCK`` sections in the kat code to leave out of the
        model; defaults to empty list.

    Returns
    -------
    :class:`.Model`
        The parsed model.

    Raises
    ------
    NotImplementedError
        If `model` contains any non-default elements. Parsing into existing models is
        unsupported.
    """
    from .legacy import KatParser

    if model:
        # Newly-created models contain an fsig, so we need to account for that
        if len(model.elements) > 1:
            raise NotImplementedError(
                "Legacy parsing of extra commands with an existing model is "
                "unsupported. Please switch to the new syntax, or only call "
                "'parse_legacy' on a complete kat file."
            )

    parser = KatParser()
    with opened_file(path, "r") as fobj:
        return parser.parse(fobj.read(), model=model, ignored_blocks=ignored_blocks)


def unparse(item, **kwargs):
    """Serialise a Finesse object (such as a model) to kat script.

    Parameters
    ----------
    item : object
        A Finesse object (such as a :class:`.Model`) to generate kat script for.

    Returns
    -------
    str
        The generated kat script.
    """
    from .generator import KatUnbuilder

    unbuilder = KatUnbuilder()
    return unbuilder.unbuild(item, **kwargs)


def unparse_file(path, item, **kwargs):
    """Serialise a model to kat script in a file.

    Parameters
    ----------
    path : str
        The kat file path to parse.

    item : object
        A Finesse object (such as a :class:`.Model`) to generate kat script for.

    Returns
    -------
    str
        The generated kat script.
    """
    from .generator import KatUnbuilder

    unbuilder = KatUnbuilder()
    with opened_file(path, "w") as fobj:
        return unbuilder.unbuild_file(fobj, item, **kwargs)


def syntax(directive, spec=None, **kwargs):
    """Get the syntax for `directive`.

    Parameters
    ----------
    directive : str
        Either the directive to retrieve syntax for as a string or a python
        object that can be created by KatScript.

    spec : :class:`.KatSpec`, optional
        The kat script specification to use. Defaults to :class:`.KatSpec`.

    Other Parameters
    ----------------
    kwargs : dict, optional
        Keyword arguments supported by :meth:`..syntax`.

    Returns
    -------
    str
        The syntax for `directive`.
    """
    if spec is None:
        from .spec import KatSpec

        spec = KatSpec()

    adapters = []
    if isinstance(directive, str):
        adapters.append(spec.directives[directive])
        doc = ClassDoc(adapters[0].factory.item_type)
        directive = adapters[0].factory.item_type
    else:
        if not inspect.isclass(directive):
            directive = type(directive)
        for key in list(spec.directives.keys()):
            adapter = spec.directives[key]
            if (adapter is not None) and (adapter.factory is not None):
                if directive == adapter.factory.item_type:
                    adapters.append(adapter)
        doc = ClassDoc(directive)

    if adapters:
        text = "Python:\n"
        text += textwrap.indent(
            str(directive).split("'")[1]
            + str(inspect.signature(directive.__init__)).replace("self, name, ", "")
            + "\n\n",
            "\t",
        )
        text += "KatScript:\n"
        for adapter in adapters:
            text += textwrap.indent(
                adapter.documenter.syntax(spec, adapter, **kwargs) + "\n\n", "\t"
            )
        text += "\n".join(doc["Summary"])
        text += "Parameters\n----------\n"
        bkp = "\n"
        tab = "\t"
        for p in doc["Parameters"]:
            text += f"""{p.name} : {p.type}{bkp}{textwrap.indent(bkp.join(p.desc), tab)}\n\n"""
        return text
    else:
        raise ValueError("There is no directive for this object.", directive)


__all__ = (
    "KatParserError",
    "KatReferenceError",
    "parse",
    "parse_file",
    "parse_legacy",
    "parse_legacy_file",
    "unparse",
    "unparse_file",
    "syntax",
)
