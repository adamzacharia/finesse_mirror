"""Finesse kat-script parser."""

import logging
from collections import defaultdict, deque

from networkx.algorithms.dag import topological_sort

from .base import BaseKatParser
from .spec import KatSpec
from .lexer import KatLexer
from .parser import (
    KatYACC,
    ModelParameterClosure,
    ModelParameterReferenceClosure,
    FunctionClosure,
)
from ..exceptions import KatParserError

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

        # State for builder.
        self._parser_spec = None
        self._added_singular = None
        self._statements = None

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
        self._parser_spec = KatSpec()

        # Mapping of adapter full names to fields to statements for instructions that can only be
        # specified once per script.
        self._added_singular = defaultdict(dict)

        # Get the fields to build in topological order, i.e. the order that ensures dependent
        # statements are parsed ahead of dependee statements. There are some exceptions such as
        # cavities which have an indirect requirement to be parsed last.
        fields = deque(topological_sort(parser.ast))

        punted = []

        while fields:
            field = fields.popleft()

            try:
                statement = parser.ast.nodes[field]["statement"]
            except KeyError as e:
                # The statement refers to another statement that's not in the current text.
                # Check if it's already in the model (e.g. if the user is parsing into an existing
                # model).
                if field not in model.elements:
                    raise KatParserError(
                        f"Field '{field}' is referenced from a statement in the script, but is not "
                        f"itself contained in the script and is also not in the model."
                    ) from e

                # The field is a reference from a parsed statement that exists in the model already,
                # so we don't need to build it.
                continue

            # FIXME: use adapter to get aliases here...
            if statement.namespace in ("cav", "cavity") and statement not in punted:
                # We cannot determine the dependencies for some elements, so the best we can do is
                # build them last.
                LOGGER.debug(
                    f"Encountered cavity statement ({statement}), moving to back of parsing queue."
                )
                fields.append(field)
                punted.append(statement)
                continue

            # Parse the first unparsed statement.
            self._parse_statement(statement, model)

        if model.analysis is None:
            # No analysis was set by the script. Default to noxaxis.
            analysis = KatSpec().actions["noxaxis"]()
            LOGGER.info(f"No analysis specified; defaulting to '{analysis.name}'.")
            model.analysis = analysis

        # UNNECESSARY?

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
                    adapter = self._parser_spec.variable_field_adapter_by_ptype(
                        el.__class__
                    )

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

        # Reset state.
        self._parser_spec = None
        self._added_singular = None
        self._statements = None

        return model

    def _parse_statement(self, statement, model):
        adapter = self._statement_adapter(statement)

        # Ensure that statements which are supposed to appear at most once do not appear more
        # than once.
        if adapter.singular:
            if statement.field in self._added_singular[adapter.full_name]:
                raise KatParserError.with_duplicate_statement(
                    adapter,
                    statement,
                    self._added_singular[adapter.full_name][statement.field],
                    self.text,
                )

            self._added_singular[adapter.full_name][statement.field] = statement

        LOGGER.debug(f"Adding {statement!s} to {model!r}")

        # Resolve parameter references like &l1.P or expressions like 1-&l1.P.
        self._resolve_references(model, statement.args, statement.kwargs)

        # Resolve parameters like a pd's node argument to point to the object reference.
        self._resolve_parameters(model, statement.args, statement.kwargs)

        if statement.namespace == "analysis":
            # Analysis syntax is special: its parameters need recursively parsed.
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

    def _statement_adapter(self, statement):
        try:
            return self._parser_spec.namespace_field_adapter(
                statement.namespace, statement.field
            )
        except KeyError as e:
            raise KatParserError.with_unsupported_field(statement, self.text) from e

    def _variable_statement_by_field(self, field_name):
        """Pop a statement from the stack by its field name.

        This only looks for non-singular namespaces like components, not commands.
        """
        for index, statement in enumerate(self._statements):
            if statement.field != field_name:
                continue

            statement_adapter = self._statement_adapter(statement)

            if statement_adapter.singular:
                # Can't reference a singular adapter.
                continue

            # Remove the statement as we return it.
            return self._statements.pop(index)

        raise ValueError(f"No statement exists with field '{field_name}'")

    def _resolve_parameters(self, model, args, kwargs):
        """Resolve instruction parameters like m1.p2.o by executing closures built by the parser."""
        for index, value in enumerate(args):
            if isinstance(value, tuple):
                # This is an action; value is (action_name, (args, kwargs)). Resolve nested
                # args/kwargs.
                self._resolve_parameters(model, *value[1])
            elif isinstance(value, ModelParameterClosure):
                args[index] = value(model)

        for key, value in kwargs.items():
            if isinstance(value, tuple):
                # This is an action; value is (action_name, (args, kwargs)). Resolve nested
                # args/kwargs.
                self._resolve_parameters(model, *value[1])
            elif isinstance(value, ModelParameterClosure):
                kwargs[key] = value(model)

    def _resolve_references(self, model, args, kwargs):
        for index, value in enumerate(args):
            if isinstance(value, tuple):
                # This is an action; value is (action_name, (args, kwargs)). Resolve nested
                # args/kwargs.
                self._resolve_references(model, *value[1])
            elif isinstance(value, ModelParameterReferenceClosure):
                args[index] = value(model)

        for key, value in kwargs.items():
            if isinstance(value, tuple):
                # This is an action; value is (action_name, (args, kwargs)). Resolve nested
                # args/kwargs.
                self._resolve_references(model, *value[1])
            elif isinstance(value, ModelParameterReferenceClosure):
                kwargs[key] = value(model)
