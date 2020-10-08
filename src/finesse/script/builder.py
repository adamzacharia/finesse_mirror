"""Model builder for parsed statements."""

import logging
from collections import deque

from networkx.algorithms.dag import topological_sort
from networkx.exception import NetworkXUnfeasible

from .base import BaseKatParser
from .spec import KatSpec
from .lexer import KatLexer
from .parser import KatYACC, BaseClosure
from .exceptions import KatParserError, KatReferenceError

LOGGER = logging.getLogger(__name__)


class KatParser(BaseKatParser):
    """Kat script lexer, parser and builder.

    Notes
    -----
    This object should not maintain any model- or component-specific state.
    """

    def __init__(self):
        super().__init__()
        self.text = None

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
        # As we have no way of detecting EOF and calling pop_state() from within the component
        # lexer, we must ensure that all files end in a newline.
        self.text = f"{text}\n"

        lexer = KatLexer()
        tokens = lexer.tokenize(self.text)

        parser = KatYACC(self.text)
        parser.parse(tokens)

        # Sort and throw errors from tokenisation and parsing that weren't thrown immediately (e.g.
        # unclosed delimiters).
        errors = sorted(
            lexer.errors + parser.errors,
            key=lambda tup: tup[1] if tup[1] is not None else float("inf"),
        )
        if errors:
            raise KatParserError.with_syntax_errors(errors, self.text)

        return self._build(parser, model)

    def _build(self, parser, model):
        """Constructs a new model or appends to an existing model using the parsed kat code."""
        # Get the fields to build in topological order, i.e. the order that ensures dependent
        # statements are parsed ahead of dependee statements. There are some exceptions such as
        # cavities which have an indirect requirement to be parsed last.
        try:
            node_names = deque(topological_sort(parser.ast))
        except NetworkXUnfeasible:
            # The script contains at least one cyclic dependency. Work out what causes them.
            from networkx.algorithms.cycles import simple_cycles

            cyclic_statements = []
            for cycle_nodes in simple_cycles(parser.ast):
                cyclic_statements.append(
                    [parser.ast.nodes[node]["statement"] for node in cycle_nodes]
                )

            raise KatParserError.with_cyclic_statements(cyclic_statements)

        punted = []

        while node_names:
            node_name = node_names.popleft()

            try:
                # Get the statement stored as node data for the node name.
                statement = parser.ast.nodes[node_name]["statement"]
            except KeyError as e:
                # The statement refers to another statement that's not in the current text.
                # Check if it's already in the model (e.g. if the user is parsing into an existing
                # model).
                if node_name not in model.elements:
                    raise KatReferenceError(node_name, model) from e

                # The node name is a reference from a parsed statement that exists in the model
                # already, so we don't need to build it.
                continue

            # FIXME: use adapter to get aliases here...
            if statement.namespace in ("cav", "cavity") and statement not in punted:
                # We cannot determine the dependencies for some elements, so the best we can do is
                # build them last.
                LOGGER.debug(
                    f"Encountered cavity statement ({statement}), moving to back of parsing queue."
                )
                node_names.append(node_name)
                punted.append(statement)
                continue

            self._build_statement(statement, model)

        if model.analysis is None:
            # No analysis was set by the script. Default to noxaxis.
            analysis = KatSpec().actions["noxaxis"]()
            LOGGER.info(f"No analysis specified; defaulting to '{analysis.name}'.")
            model.analysis = analysis

        return model

    def _build_statement(self, statement, model):
        LOGGER.debug(f"Adding {statement!s} to {model!r}")

        try:
            # Resolve closures to instead point to the real Python objects.
            self._resolve_closures(model, statement.args, statement.kwargs)

            # Do what the instruction is supposed to do: add the component to the model,
            # set the model field, etc.
            statement.adapter.apply(model, statement)
        except Exception as e:
            # Raise exception with bad line.
            raise KatParserError.with_parsed_statement(e, statement, self.text) from e

    def _resolve_closures(self, model, args, kwargs):
        """Resolve statement closures to point to their real model targets.

        This replaces in the passed `args` and `kwargs` data structures closures encapsulating
        parameters like `m1.p2.o`, `&l1.P`, `1-&l1.P`, etc. with objects that are either themselves
        part of the model (e.g. :class:`.Mirror`) or contain references to the model (e.g.
        :class:`.ParameterRef` or :class:`.Operation`).
        """
        for index, value in enumerate(args):
            if isinstance(value, tuple):
                # This is an action; value is (action_name, (args, kwargs)). Resolve nested
                # args/kwargs.
                self._resolve_closures(model, *value[1])
            elif isinstance(value, BaseClosure):
                args[index] = value(model)

        for key, value in kwargs.items():
            if isinstance(value, tuple):
                # This is an action; value is (action_name, (args, kwargs)). Resolve nested
                # args/kwargs.
                self._resolve_closures(model, *value[1])
            elif isinstance(value, BaseClosure):
                kwargs[key] = value(model)
