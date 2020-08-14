# flake8: noqa

"""Finesse kat-script parser."""

import logging
from collections import defaultdict

from .base import BaseKatParser
from .spec import KatSpec
from .lexer import KatLexer
from .grammar import KatYACC, ModelParameterClosure, FunctionClosure
from ..exceptions import KatParserError
from .. import DEFAULT_HANDLER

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

        self._lex = KatLexer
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
        # Mapping of adapter full names to fields to statements for instructions that can only be
        # specified once per script.
        singular_instructions_added = defaultdict(dict)

        # Loop over statements sorted first by their corresponding adapter priority (ensuring that
        # components like mirrors get added ahead of spaces, which may reference mirrors), then by
        # the order in which they appeared in the file. This ensures that statements with equal
        # priority are always parsed in order of appearance, which prevents confusing errors such as
        # when a command gets written twice and the parser rejects the one appearing earlier in the
        # file.
        for namespace in sorted(
            parser.instructions, key=parser_spec.namespace_priority
        ):
            for statement in sorted(
                parser.instructions[namespace], key=lambda statement: statement.lineno
            ):
                try:
                    adapter = parser_spec.namespace_field_adapter(
                        namespace, statement.field
                    )
                except KeyError as e:
                    raise KatParserError.with_unsupported_field(
                        statement, self.text
                    ) from e

                if adapter.singular:
                    if (
                        statement.field
                        in singular_instructions_added[adapter.full_name]
                    ):
                        raise KatParserError.with_duplicate_statement(
                            adapter,
                            statement,
                            singular_instructions_added[adapter.full_name][
                                statement.field
                            ],
                            self.text,
                        )

                    singular_instructions_added[adapter.full_name][
                        statement.field
                    ] = statement

                LOGGER.debug(
                    f"Adding '{namespace} {statement.field}' ({statement!s}) to {model!r}"
                )

                # Resolve parameters like a pd's node argument to point to the object reference.
                _resolve_parameters(model, statement.args, statement.kwargs)

                if namespace == "analysis":
                    _resolve_analysis_args(model, statement.args, statement.kwargs)

                try:
                    # Do what the instruction is supposed to do: add the component to the model,
                    # set the model field, etc.
                    adapter.apply(model, statement)
                except Exception as e:
                    # Raise exception with bad line.
                    raise KatParserError.with_parsed_statement(
                        e, adapter, statement, self.text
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
                    # Find the element's adapter.
                    adapter = parser_spec.variable_field_adapter_by_ptype(el.__class__)

                    # Find the line the instruction was on.
                    statement = parser.statement_for_built_variable_field_object(
                        adapter, el
                    )

                    if statement is None:
                        # Just reraise.
                        raise e

                    raise KatParserError.with_parsed_statement(
                        e, adapter, statement, self.text
                    ) from e

        return model
