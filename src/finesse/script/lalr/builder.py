"""Model builder for parsed statements."""

import re
import logging

import networkx as nx
from networkx.algorithms.dag import topological_sort
from networkx.exception import NetworkXUnfeasible

from .base import BaseKatParser
from .spec import KatSpec
from .lexer import KatLexer
from .parser import KatYACC, BaseClosure
from .exceptions import KatParserError, KatReferenceError, DirectiveNotFoundError
from ...utilities import ngettext, option_list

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

    def _parse(self, text):
        """Parses kat code into an abstract syntax tree.

        Parameters
        ----------
        text : str
            String containing the kat code to be parsed.

        Returns
        -------
        :class:`.KatYACC`
            The parser object containing the parsed abstract syntax tree.

        Raises
        ------
        :class:`.KatParserError`
            If an error occurs during parsing.
        """
        # As we have no way of detecting EOF and calling pop_state() from within the component
        # lexer, we must ensure that all files end in a newline.
        self.text = f"{text}\n"

        lexer = KatLexer()
        tokens = lexer.tokenize(self.text)

        parser = KatYACC(self.text)

        try:
            parser.parse(tokens)
        except DirectiveNotFoundError as e:
            # A directive was not found.
            msg = str(e)

            # Try to figure out what the user meant.
            possibilities = [
                f"'{guess}'" for guess in KatSpec().match_fuzzy_directive(e.directive)
            ]

            if possibilities:
                msg += f" Perhaps you meant {option_list(possibilities)}?"

            raise KatParserError.with_syntax_error(
                msg, e.lineno, e.index, script=self.text
            ) from e

        # Sort and throw errors from tokenisation and parsing that weren't thrown immediately (e.g.
        # unclosed delimiters).
        errors = sorted(
            lexer.errors + parser.errors,
            key=lambda tup: tup[1] if tup[1] is not None else float("inf"),
        )
        if errors:
            raise KatParserError.with_syntax_errors(errors, self.text)

        return parser

    def _build(self, parser, model):
        """Updates the specified model using the parsed syntax.

        Parameters
        ----------
        parser : :class:`.KatYACC`
            The parser object containing the parsed abstract syntax tree.

        model : :class:`.Model`
            Model object to update.

        Returns
        -------
        :class:`.Model`
            The updated model.

        Raises
        ------
        :class:`.KatParserError`
            If an error occurs during building.
        """

        def build_from(node_names):
            for node_name in node_names:
                try:
                    ast_node = parser.ast.nodes[node_name]

                    # Get the statement stored as node data for the node name.
                    statement = ast_node["statement"]
                except KeyError as e:
                    # The statement refers to another statement that's not in the current text.
                    # Check if it's already in the model (e.g. if the user is parsing into an
                    # existing model).
                    if node_name not in model.elements:
                        raise KatReferenceError(node_name, model) from e

                    # The node name is a reference from a parsed statement that exists in the model
                    # already, so we don't need to build it.
                    continue

                self._build_statement(statement, model)

        def node_build_order(graph):
            # Get the nodes to build in topological order, i.e. the order that ensures dependent
            # statements are parsed ahead of dependee statements. There are some exceptions such as
            # cavities which have an indirect requirement to be parsed last.
            try:
                # Convert to list to avoid issues from changing graph during iteration later.
                return list(topological_sort(graph))
            except NetworkXUnfeasible:
                # The script contains at least one cyclic dependency. Work out what causes them.
                from networkx.algorithms.cycles import simple_cycles

                cyclic_statements = []
                for cycle_nodes in simple_cycles(parser.ast):
                    cyclic_statements.append(
                        [parser.ast.nodes[node]["statement"] for node in cycle_nodes]
                    )

                raise KatParserError.with_cyclic_statements(cyclic_statements)

        # Split the nodes into groups depending on whether they descend from a node with the
        # "build_last" flag.
        first_build_nodes = set(parser.ast.nodes)
        second_build_nodes = set()
        for node, statement in parser.ast.nodes(data="statement"):
            if (
                not getattr(statement, "build_last", False)
                or node in second_build_nodes
            ):
                continue

            # All nodes that descend from (depend on) specified node.
            descendants = nx.algorithms.dag.descendants(parser.ast, node)

            # Move node and descendants from first to second build step.
            first_build_nodes.remove(node)
            first_build_nodes.difference_update(descendants)
            second_build_nodes.add(node)
            second_build_nodes.update(descendants)

        first_build_subgraph = parser.ast.subgraph(first_build_nodes)
        first_build_order = node_build_order(first_build_subgraph)
        LOGGER.debug(f"First pass build order: {', '.join(first_build_order)}")

        # First build pass. Most elements will be built here, but some that have implicit
        # dependencies (e.g. cavities) or that depend on an element with implicit dependencies (e.g.
        # cavity property detectors) will not necessarily build here due to the topological order.
        build_from(first_build_order)

        # Compute the topological order for the nodes ignored in the last step.
        second_build_subgraph = parser.ast.subgraph(second_build_nodes)
        second_build_order = node_build_order(second_build_subgraph)
        LOGGER.debug(f"Second pass build order: {', '.join(second_build_order)}")

        # Second build pass: all the elements that weren't built in the first step, such as
        # cavities, and those that depend on these elements.
        build_from(second_build_order)

        if model.analysis is None:
            # No analysis was set by the script. Default to noxaxis.
            analysis = KatSpec().actions["noxaxis"]()
            LOGGER.info(f"No analysis specified; defaulting to '{analysis.name}'.")
            model.analysis = analysis

        return model

    def _build_statement(self, statement, model):
        LOGGER.debug(f"Building {statement!s} into {model!r}.")

        try:
            # Resolve closures to instead point to the real Python objects.
            self._resolve_closures(model, statement.args, statement.kwargs)

            # Do what the instruction is supposed to do: add the component to the model,
            # set the model field, etc.
            statement.adapter.apply(model, statement)
        except Exception as e:
            # Actions set the particular sub-statement that caused the error.
            statement = getattr(e, "statement", statement)

            # Replace the called method name with the instruction's canonical name.
            msg = re.sub(
                r"(\<lambda\>|\w+)\(\)", f"'{statement.user_directive}'", e.args[0],
            )

            if isinstance(e, TypeError):
                # Compile some patterns to use to figure out why the call failed.
                unexpected_kwarg = re.match(
                    fr"'{statement.user_directive}' got an unexpected keyword argument '\w+'",
                    msg,
                )
                too_many_args = re.match(
                    fr"'{statement.user_directive}' takes (\d+) positional arguments? but (\d+) "
                    fr"were given",
                    msg,
                )

                if unexpected_kwarg:
                    kwarglist = ", ".join(statement.adapter.signature_keyword_args)
                    msg = f"{msg} (available keyword arguments: {kwarglist})"
                elif too_many_args:
                    # Positional args issue.
                    arglist = ", ".join(statement.adapter.signature_positional_args)
                    supported_nargs = statement.adapter.signature_type_nargs
                    extra_nargs = statement.adapter.signature_type_extra_nargs

                    argstr = ngettext(
                        supported_nargs, "argument", "arguments", sub=False
                    )
                    ngiven = int(too_many_args.group(2)) - extra_nargs

                    msg = (
                        f"'{statement.user_directive}' takes {supported_nargs} positional "
                        f"{argstr} ({arglist}) but {ngiven} were given"
                    )

            # Update the exception message.
            e.args = (msg, *e.args[1:]) if len(e.args) >= 1 else (msg,)

            # Raise exception with bad line.
            raise KatParserError.with_parsed_statement(e, statement, self.text)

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
