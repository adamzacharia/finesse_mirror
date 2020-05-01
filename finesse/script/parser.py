# flake8: noqa

"""Finesse kat-script parser."""

import logging

from finesse import Model
from finesse.exceptions import KatParserError
from finesse.script.base import BaseKatParser
from finesse.script.spec import KatSpec
from finesse.script.lexer import KatLEX
from finesse.script.grammar import KatYACC

LOGGER = logging.getLogger(__name__)
KATSPEC = KatSpec()


def _resolve(model, args, kwargs):
    """Resolve parameters and lambda functions contained in an instruction's args and kwargs.

    This parameters parameters like "l1.p1" to the corresponding model object, and lambda functions
    built from expressions to parameter references.
    """
    _resolve_parameters(model, args, kwargs)
    _resolve_references(model, args, kwargs)


def _resolve_parameters(model, args, kwargs):
    """Convert parameter strings like "l1.p1" to references to Python objects.

    This is called recursively in the case of actions, which can contain nested actions with their
    own parameters.
    """
    for i, v in enumerate(args):
        if isinstance(v, tuple):
            # This is an action; v is (action_name, (args, kwargs)).
            _resolve_parameters(model, *v[1])
            return

        if not isinstance(v, str) or "." not in v:
            continue

        port = model.elements[v.split(".")[0]]

        for attr in v.split(".")[1:]:
            port = getattr(port, attr)

        args[i] = port

    for k, v in kwargs.items():
        if isinstance(v, tuple):
            # This is an action; v is (action_name, (args, kwargs)).
            _resolve_parameters(model, *v[1])
            return

        if not isinstance(v, str) or "." not in v:
            continue

        port = model.elements[v.split(".")[0]]

        for attr in v.split(".")[1:]:
            port = getattr(port, attr)

        kwargs[k] = port


def _resolve_references(model, args, kwargs):
    """Convert reference strings like "&l1.p1" to Finesse parameters.

    This is called recursively in the case of actions, which can contain nested actions with their
    own parameters.
    """
    for i, v in enumerate(args):
        if isinstance(v, tuple):
            # This is an action; v is (action_name, (args, kwargs)).
            _resolve_references(model, *v[1])
            return

        if not callable(v):
            continue

        args[i] = v(model)
        try:
            args[i] = args[i].parameter
        except AttributeError:
            pass

    for k, v in kwargs.items():
        if isinstance(v, tuple):
            # This is an action; v is (action_name, (args, kwargs)).
            _resolve_references(model, *v[1])
            return

        if not callable(v):
            continue

        kwargs[k] = v(model)
        try:
            kwargs[k] = kwargs[k].parameter
        except AttributeError:
            pass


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
        # newline
        self.text = f"{text}\n"

        if LOGGER.isEnabledFor(logging.DEBUG):
            LOGGER.debug("Inferred tokens:")
            # `tokenize` returns a generator so we can't share it with the tokens = ... call below.
            for token in lexer.tokenize(self.text):
                LOGGER.debug(token)

        tokens = lexer.tokenize(self.text)
        parser.parse(tokens)

        errors = sorted(lexer.errors + parser.errors, key=lambda tup: tup[1])
        if len(errors) > 0:
            raise KatParserError.with_syntax_errors(errors, self.text)

        if model is not None:
            LOGGER.info(f"Parsing into existing model {model!r}.")
        else:
            model = Model()

        return self._build(parser, model)

    def _build(self, parser, model):
        """Constructs a new model or appends to an existing model using the parsed kat code."""
        # Define lookup function for parsing order.
        available_namespaces = list(KATSPEC.field_map)
        order_func = lambda namespace: available_namespaces.index(namespace)

        # Loop over instructions using the order of the parser map to define priority.
        for namespace in sorted(parser.instructions, key=order_func):
            spec_fields = KATSPEC.namespace_fields(namespace)

            for field, (args, kwargs, lineno) in parser.instructions[namespace].items():
                if isinstance(spec_fields, dict):
                    # Only specific FIELD values are supported by this namespace.
                    if field not in spec_fields:
                        raise KatParserError.with_unsupported_field(
                            field, namespace, lineno, None, self.text,
                        )

                    spec = spec_fields[field]
                else:
                    spec = spec_fields

                # Resolve args and kwargs to Python references.
                _resolve(model, args, kwargs)

                try:
                    # Do what the instruction is supposed to do: add the component to the model,
                    # set the model field, etc.
                    spec.execute(model, field, *args, **kwargs)
                except Exception as e:
                    # Raise exception with bad line.
                    raise KatParserError.with_parsed_instruction(
                        e, spec, lineno, self.text
                    ) from e

        if model.analysis is None:
            # No analysis was set by the script. Default to noxaxis.
            analysis = KATSPEC.actions["noxaxis"]()
            LOGGER.info(f"No analysis specified; defaulting to '{analysis.name}'.")
            model.analysis = analysis

        return model
