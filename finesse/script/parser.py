# flake8: noqa

"""Finesse kat-script parser."""

import logging

from finesse.exceptions import KatParserError
from finesse.script.base import BaseKatParser
from finesse.script.spec import KatSpec
from finesse.script.lexer import KatLEX
from finesse.script.grammar import KatYACC, ModelParameterClosure, FunctionClosure

LOGGER = logging.getLogger(__name__)


def _resolve_analysis_args(model, args, kwargs):
    """Resolve analysis instruction arguments.

    This resolves elements referenced by analyses, such as locks, and :class:`.FunctionClosure`
    objects.
    """
    for i, value in enumerate(args):
        if isinstance(value, tuple):
            # This is an action; value is (action_name, (args, kwargs)). Resolve nested args/kwargs.
            _resolve_analysis_args(model, *value[1])
        else:
            if isinstance(value, FunctionClosure):
                res = value(model)
            else:
                # Check if the value is an element name.
                res = model.elements.get(value)

            if res:
                args[i] = res

    for k, value in kwargs.items():
        if isinstance(value, tuple):
            # This is an action; value is (action_name, (args, kwargs)). Resolve nested args/kwargs.
            _resolve_analysis_args(model, *value[1])
        else:
            if isinstance(value, FunctionClosure):
                res = value(model)
            else:
                try:
                    # Check if the value is an element name.
                    res = model.elements.get(value)
                except TypeError:
                    res = None  # Ignore non hashable error

            if res:
                kwargs[k] = res


def _resolve_parameters(model, args, kwargs):
    """Resolve instruction parameters like m1.p2.o by executing closures built by the parser."""
    for index, value in enumerate(args):
        if isinstance(value, tuple):
            # This is an action; value is (action_name, (args, kwargs)). Resolve nested args/kwargs.
            _resolve_parameters(model, *value[1])
        elif isinstance(value, ModelParameterClosure):
            args[index] = value(model)

    for key, value in kwargs.items():
        if isinstance(value, tuple):
            # This is an action; value is (action_name, (args, kwargs)). Resolve nested args/kwargs.
            _resolve_parameters(model, *value[1])
        elif isinstance(value, ModelParameterClosure):
            kwargs[key] = value(model)


class KatParser(BaseKatParser):
    """Kat script lexer, parser and builder.

    Notes
    -----
    This object should not maintain any model- or component-specific state.
    """

    def __init__(self):
        super().__init__()
        self.text = None

        self._lex = KatLEX
        self._yacc = KatYACC

    def _do_parse(self, text, model):
        """Parses kat code into a model.

        Parameters
        ----------
        text : str
            String containing the kat code to be parsed.

        model : :class:`.Model`, optional
            Model object to add components to. If not specified, a new model will be created.

        Returns
        -------
        :class:`.Model`
            The constructed model.

        Raises
        ------
        KatParserError
            If an error occurs during parsing.
        """
        lexer = self._lex()
        parser = self._yacc()

        # As we have no way of detecting EOF and calling pop_state() from
        # within the component lexer, we must ensure that all files end in a
        # newline.
        self.text = f"{text}\n"

        tokens = lexer.tokenize(self.text)
        parser.parse(tokens)

        errors = sorted(
            lexer.errors + parser.errors,
            key=lambda tup: tup[1] if tup[1] is not None else float("inf"),
        )

        if errors:
            raise KatParserError.with_syntax_errors(errors, self.text)

        return self._build(parser, model)

    def _build(self, parser, model):
        """Constructs a new model or appends to an existing model using the parsed kat code."""
        parser_spec = KatSpec()

        self._check_for_issues(parser, model)

        # Define lookup function for parsing order.
        available_namespaces = list(parser_spec.namespaces)
        order_func = lambda namespace: available_namespaces.index(namespace)

        # Loop over instructions using the order of the parser map to define priority. This priority
        # ensures that components like mirrors get added ahead of spaces, which may reference
        # mirrors.
        for namespace in sorted(parser.instructions, key=order_func):
            for field, (args, kwargs, lineno) in parser.instructions[namespace].items():
                try:
                    spec = parser_spec.namespace_field_spec(namespace, field)
                except KeyError as e:
                    raise KatParserError.with_unsupported_field(
                        field, namespace, lineno, None, self.text,
                    ) from e

                LOGGER.debug(f"Adding '{namespace} {field}' to {model!r}")

                # Resolve parameters like a pd's node argument to point to the object reference.
                _resolve_parameters(model, args, kwargs)

                if namespace == "analysis":
                    _resolve_analysis_args(model, args, kwargs)

                try:
                    # Do what the instruction is supposed to do: add the component to the model,
                    # set the model field, etc.
                    spec.apply(model, field, *args, **kwargs)
                except Exception as e:
                    # Raise exception with bad line.
                    raise KatParserError.with_parsed_instruction(
                        e, spec, lineno, self.text
                    ) from e

        if model.analysis is None:
            # No analysis was set by the script. Default to noxaxis.
            analysis = KatSpec().actions["noxaxis"]()
            LOGGER.info(f"No analysis specified; defaulting to '{analysis.name}'.")
            model.analysis = analysis

        # Resolve parameters containing references, like &l1.P or expressions like 1-&l1.P now that
        # everything is parsed. This can't be done while each instruction is being executed above
        # because some references may refer to elements not yet at that point instantiated.
        for el in model.elements.values():
            for p in el.parameters:
                try:
                    p.resolve()
                except ValueError as e:
                    # The reference is invalid, e.g. it refers to its own value or a non-existent
                    # component.
                    # Find the line the instruction was on.
                    parsed = self._parsed_field(parser, namespace, el.name)

                    if parsed is None:
                        # Just reraise.
                        raise e

                    _, _, lineno = parsed

                    raise KatParserError.with_parsed_instruction(
                        e,
                        parser_spec.namespace_field_spec(namespace, el.name),
                        lineno,
                        self.text,
                    ) from e

        return model

    def _parsed_field(self, parser, namespace, field):
        """Get the parsed instance of the specified namespace and field."""
        if namespace in parser.instructions and field in parser.instructions[namespace]:
            return parser.instructions[namespace][field]

    def _has_parsed_field(self, parser, namespace, field):
        """Check if the parsed script has at least one of the specified field and namespace."""
        return self._parsed_field(parser, namespace, field) is not None

    def _check_for_issues(self, parser, model):
        """Check for potential issues with the parsed script.

        This is not for syntax errors, but rather for warning about potential issues with the
        way the provided script was defined.
        """
        # Check for the presence of both `maxtem` and `modes`.
        if self._has_parsed_field(parser, "model", "maxtem") and self._has_parsed_field(
            parser, "model", "modes"
        ):
            LOGGER.warning(
                "Both 'maxtem' and 'modes' commands were specified. Ensure this is what you want."
            )
