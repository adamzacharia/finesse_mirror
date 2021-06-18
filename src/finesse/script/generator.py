"""Kat script generator."""

import logging
from io import StringIO
from functools import singledispatchmethod
from inspect import Parameter as SigParameter
from collections.abc import Iterable

import numpy as np

from ..model import Model
from ..element import ModelElement
from ..parameter import Parameter, ParameterRef
from ..symbols import OPERATORS, FUNCTIONS, Operation, Constant
from ..enums import ModulatorType
from ..components import Port, Node
from ..analysis.actions import Action
from ..utilities.types import issubtype
from .containers import (
    KatCoordinate,
    KatToken,
    KatNumberToken,
    KatStringToken,
    KatWhitespaceToken,
    KatNoneToken,
    KatScript,
    KatElement,
    KatFunction,
    KatKwarg,
    KatExpression,
    KatGroupedExpression,
    KatArray,
)
from .tokens import LITERALS
from .spec import KatSpec
from .graph import ROOT_NODE_NAME, KatNodeType, KatEdgeType, KatGraph
from .adapter import DumpParameter
from .util import scriptsorted, merge_attributes


LOGGER = logging.getLogger(__name__)


def _first_token(node_data):
    """Get the first occurring token in `node_data`.

    This is usually `node_data["token"]` but for e.g. grouped expressions it is the
    first "(" in `node_data["extra_tokens"]`.
    """
    tokens = []
    if token := node_data.get("token"):
        tokens.append(token)
    if extras := node_data.get("extra_tokens"):
        tokens.extend(extras)
    return next(iter(scriptsorted(tokens)))


class ElementContainer:
    """Container for top level model elements, used by the generator."""

    def __init__(self, element):
        self.element = element

    def __repr__(self):
        return f"{self.__class__.__name__}({repr(self.element)})"


class CommandContainer:
    """Container for top level commands, used by the generator."""

    def __init__(self, adapter, params):
        self.adapter = adapter
        self.params = params

    def __repr__(self):
        return f"{self.__class__.__name__}({self.adapter.full_name})"


class KatUnbuilder:
    """Model to KatScript converter.

    This class defines single-dispatch methods to recursively fill Finesse objects into
    a :class:`.KatGraph`. The graph is then serialised to KatScript via
    :class:`.KatUnfiller`.

    The single-dispatch uses the type of the object to create appropriate nodes and
    edges in the :class:`.KatGraph`.

    Typically unbuilding starts with the passing of a :class:`.Model` to
    :meth:`~.KatUnbuilder.unbuild` or :meth:`~.KatUnbuilder.unbuild_file`. The
    single-dispatch method that handles models then extracts the elements, commands and
    analyses and passes them recursively to the same single-dispatch, whereupon matching
    fill methods further handle them. The underlying tokens that form Finesse objects
    are eventually reached by recursively calling the fill method, and these are added
    as terminal nodes in the graph and connected to their parents by edges.

    Special behaviour applies in some cases. One such case is the handling of objects
    from containers with corresponding type annotations specifying that they are
    :class:`.Parameter` objects. These are assumed to have *name* KatScript
    representation, rather than value. This is used for example in the dumping of axis
    parameters, which must be written as e.g. `xaxis(m1.phi, ...)` rather than `xaxis(0,
    ...)` (in the case that `m1.phi` has value `0`).
    """

    # Model element types not dumped.
    IGNORED_ELEMENTS = [
        # Models always contain an Fsig. The actual value is dumped as a command.
        "Fsig",
    ]

    # FIXME: move to KatSpec.
    UNARY_OPERATORS = {
        "pos": "+",
        "neg": "-",
    }

    # Reverse dicts for various types.
    LITERAL_MAP = dict((value, key) for key, value in LITERALS.items())

    def __init__(self, spec=None):
        if spec is None:
            spec = KatSpec()

        self.spec = spec
        self.graph = None
        self._position = None

    def unbuild(self, *args, **kwargs):
        fobj = StringIO()
        self.unbuild_file(fobj, *args, **kwargs)
        fobj.seek(0)
        return fobj.read()

    def unbuild_file(
        self,
        fobj,
        item,
        ref_graph=None,
        ref_node=None,
        keyword_defaults=False,
        prefer_keywords=True,
    ):
        """Generate KatScript for `item` and write to `fobj`.

        Parameters
        ----------
        fobj : :class:`io.FileIO`
            The file object to write KatScript to. This should be opened in text mode.

        item : object
            The object to generate KatScript for. This is normally a :class:`.Model` but
            can be any Finesse object.

        ref_graph : :class:`.KatGraph`, optional
            The reference syntax graph to use during KatScript generation. If specified,
            the nodes representing `item` and any Finesse objects contained therein will
            be copied and updated from it. This preserves formatting such as whitespace
            and comments.

        ref_node : :class:`str, optional
            The reference node to use when unparsing `item`. This is only used if
            `ref_graph` is specified. If `ref_graph` is given but `ref_node` is not,
            `ref_node` is assumed to be the graph root. If the graph does not contain
            a root node, a :class:`ValueError` is raised.

        function_defaults : :class:`bool`, optional
            Generate default commands and actions even if they are set to their default
            values and would therefore generate Finesse objects in the same state when
            later parsed. If `ref_graph` is specified and a command or action is present
            as a node, however, it is generated regardless of whether its value is the
            default or not. Defaults to `False`.

        keyword_defaults : :class:`bool`, optional
            Generate default keyword arguments even if they are set to their default
            values and would therefore generate Finesse objects in the same state when
            later parsed. If `ref_graph` is specified and a keyword argument is present
            as a node, however, it is generated regardless of whether its value is the
            default or not. Defaults to `False`.

        prefer_keywords : :class:`bool`, optional
            Prefer generating keyword arguments over positional arguments, where
            allowed. If a parameter can be a keyword argument, i.e. it is not
            positional-only, it is dumped as a keyword argument if this is `True`. This
            setting is ignored if `ref_node` is specified and a reference argument for
            the parameter is found (whereupon the original style is reused). Defaults to
            `True`.
        """
        if ref_graph is not None:
            if ref_node is None:
                # Let the user specify the starting node if they know what they're
                # doing.
                if ROOT_NODE_NAME not in ref_graph:
                    raise ValueError(
                        f"if ref_node is not specified, ref_graph must contain a root "
                        f"node named {ROOT_NODE_NAME}"
                    )
                ref_node = ROOT_NODE_NAME

            LOGGER.debug(
                f"using {repr(ref_graph)} at node {ref_node} as a reference to unbuild "
                f"{repr(item)}"
            )

        self.graph = KatGraph()
        self.ref_graph = ref_graph
        self.keyword_defaults = keyword_defaults
        self.prefer_keywords = prefer_keywords
        self.position = KatCoordinate(1, 1)

        # Fill the graph.
        if self._fill(item, ROOT_NODE_NAME, ref_node=ref_node):
            # Generate KatScript from the graph.
            unfiller = KatUnfiller()
            unfiller.unfill_file(fobj, ROOT_NODE_NAME, self.graph)
        else:
            LOGGER.debug(f"no script generated for {repr(item)}")

    @property
    def position(self):
        return self._position

    @position.setter
    def position(self, position):
        LOGGER.debug(f"setting position to {position}")
        self._position = position

    @property
    def lineno(self):
        return self.position.lineno

    @property
    def index(self):
        return self.position.index

    def _fill(self, value, path, ref_node=None, **attributes):
        LOGGER.debug(
            f"filling {repr(value)} ({type(value).__name__}) into graph at {repr(path)}"
        )

        assert path not in self.graph

        if filled_attributes := self._do_fill(value, path, ref_node=ref_node):
            attributes = merge_attributes(attributes, filled_attributes)
            self.graph.add_node(path, **attributes)
        else:
            LOGGER.debug(f"nothing to add for {value}")

        return attributes

    @singledispatchmethod
    def _do_fill(self, item, path, ref_node=None):
        """Get the attributes for `item` to be added to the corresponding node."""
        # This is the default dispatch when the type isn't recognised.
        raise NotImplementedError(
            f"don't know how to fill type '{item.__class__.__name__}'"
        )

    @_do_fill.register(Model)
    def _(self, model, path, ref_node=None):
        elements = dict(model.elements)
        extra_tokens = []
        order = 0

        if ref_node:
            ref_extras = scriptsorted(self.ref_graph.nodes[ref_node]["extra_tokens"])

            for node, data in self.ref_graph.sorted_dependent_argument_nodes(
                ref_node, data=True
            ):
                if data["type"] is KatNodeType.ELEMENT:
                    element_name = data["name_token"].raw_value

                    try:
                        element = elements.pop(element_name)
                    except KeyError:
                        LOGGER.debug(
                            f"reference element {repr(element_name)} no longer present"
                        )
                        continue
                    else:
                        LOGGER.debug(
                            f"reference element {repr(element_name)} still present"
                        )
                        item = ElementContainer(element)
                elif data["type"] is KatNodeType.FUNCTION:
                    # Not implemented yet.
                    continue

                # Reuse any extra tokens specified in the argument's parent up until
                # `token`, ensuring there is a delimiter.
                extra_tokens.extend(
                    self._handle_script_arg_extras(order, data["token"], ref_extras)
                )

                argument_path = self.graph.item_node_name(order, path)
                if self._fill(item, argument_path, ref_node=node):
                    self.graph.add_edge(
                        argument_path, path, type=KatEdgeType.ARGUMENT, order=order
                    )

                    order += 1
        else:
            ref_extras = []

        # Add any remaining extras.
        extra_tokens.extend(self._maybe_reuse_extras(ref_extras))

        # Components, detectors, etc.
        for element in elements.values():
            if order > 0:
                extra_tokens.append(self._use_token(self._newline_token()))

            # Define a proxy so we can differentiate model element definitions from
            # references to model elements.
            proxy = ElementContainer(element)
            element_path = self.graph.item_node_name(order, path)
            if self._fill(proxy, element_path):
                self.graph.add_edge(
                    element_path, path, type=KatEdgeType.ARGUMENT, order=order
                )

                order += 1

        # Commands.
        for adapter in self.spec.commands.values():
            command_params = adapter.get(model)

            if command_params is None:
                # Nothing to dump.
                continue

            if adapter.singular:
                # The getter should return a single kwargs dict.
                command_params = [command_params]

            # There are command(s) to dump for this adapter.
            for params in command_params:
                if order > 0:
                    extra_tokens.append(self._use_token(self._newline_token()))

                proxy = CommandContainer(adapter, params)
                command_path = self.graph.item_node_name(order, path)
                if self._fill(proxy, command_path):
                    self.graph.add_edge(
                        command_path, path, type=KatEdgeType.ARGUMENT, order=order
                    )

                    order += 1

        # Analysis.
        if model.analysis:
            if order > 0:
                extra_tokens.append(self._use_token(self._newline_token()))

            analysis_path = self.graph.item_node_name(order, path)
            if self._fill(model.analysis, analysis_path):
                self.graph.add_edge(
                    analysis_path, path, type=KatEdgeType.ARGUMENT, order=order
                )

                order += 1

        return {"type": KatNodeType.ROOT, "extra_tokens": extra_tokens}

    @_do_fill.register(ElementContainer)
    def _(self, proxy, path, ref_node=None):
        """Model element definitions."""
        element = proxy.element

        if element.__class__.__name__ in self.IGNORED_ELEMENTS:
            LOGGER.debug(f"skipping filling of ignored element {element}")
            return

        adapter = self.spec.adapter_by_setter(type(element))
        params = adapter.get(element)

        if not params:
            # Adapter indicated not to dump this element.
            return

        name, kwargs = params
        extra_tokens = []

        if ref_node:
            data = self.ref_graph.nodes[ref_node]
            ref_extras = scriptsorted(data["extra_tokens"])
            ref_token = data["token"]
            ref_name_token = data["name_token"]

            token = self._reuse_token(ref_token)

            # Fill in extras between directive and name.
            extra_tokens.extend(
                self._maybe_reuse_extras(
                    ref_extras,
                    predicate=lambda extra: extra.start < ref_name_token.start,
                )
            )

            name_token = self._reuse_token(ref_name_token)

            # Fill in the arguments.
            extra_tokens.extend(
                self._fill_element_args(
                    kwargs, path, ref_node=ref_node, ref_extras=ref_extras
                )
            )

            # Add any remaining extras.
            extra_tokens.extend(self._maybe_reuse_extras(ref_extras))
        else:
            token = self._use_token(self._name_token(adapter.full_name))
            extra_tokens.append(self._use_token(self._space_token()))
            name_token = self._use_token(self._name_token(name))
            extra_tokens.extend(self._fill_element_args(kwargs, path))

        return {
            "token": token,
            "name_token": name_token,
            "type": KatNodeType.ELEMENT,
            "extra_tokens": extra_tokens,
        }

    @_do_fill.register(CommandContainer)
    def _(self, proxy, path, ref_node=None):
        """Command definitions."""
        adapter = proxy.adapter
        params = proxy.params

        LOGGER.debug(f"{params=}, {adapter=}")
        if not params:
            # Adapter indicated not to dump this element.
            return

        return self._fill_function(adapter, params, path, ref_node=ref_node)

    @_do_fill.register(Action)
    def _(self, action, path, ref_node=None):
        adapter = self.spec.adapter_by_setter(type(action))
        params = adapter.get(action)

        if not params:
            # Adapter indicated not to dump this element.
            return

        return self._fill_function(adapter, params, path, ref_node=ref_node)

    @_do_fill.register(DumpParameter)
    def _(self, parameter, path, ref_node=None):
        """Dump parameters are created by :meth:`.BaseAdapter.get` and wrap the
        attributes of Finesse objects' names, values and type annotations in one object.

        For most dump parameters, the contained value is extracted and passed again to
        the fill method but in the case of :class:`.Parameter` objects annotated as
        such, the parameter is dumped as a name token. This behaviour is required to
        dump :class:`.Parameter` objects contained within axes and detectors that would
        otherwise be dumped by value.
        """
        if parameter.annotation and issubtype(Parameter, parameter.annotation):
            # The type hint for this parameter specifies that it is a
            # :class:`.Parameter`. Dump it in name form (see #317).
            assert isinstance(parameter.value, Parameter)
            LOGGER.debug(
                f"filling {parameter.value} as a name token as it represents a target"
            )

            return {
                "token": self._maybe_reuse_value(
                    parameter.value.full_name, self._name_token, ref_node=ref_node
                ),
                "type": KatNodeType.VALUE,
            }

        return self._fill(parameter.value, path, ref_node=ref_node)

    @_do_fill.register(Parameter)
    def _(self, parameter, path, ref_node=None):
        return self._fill(parameter.value, path, ref_node=ref_node)

    @_do_fill.register(ParameterRef)
    def _(self, reference, path, ref_node=None):
        if reference.parameter.is_default_for_owner:
            # We can generate without the ".value" part.
            param = reference.owner.name
        else:
            param = reference.name

        value = f"&{param}"

        return {
            "token": self._maybe_reuse_value(
                value, self._name_token, ref_node=ref_node
            ),
            "type": KatNodeType.PARAMETER_REFERENCE,
        }

    @_do_fill.register(ModelElement)
    def _(self, value, path, ref_node=None):
        """Reference to a model element.

        Model element definitions are matched as :class:`.ElementContainer`.
        """
        return {
            "token": self._maybe_reuse_value(
                value.name, self._name_token, ref_node=ref_node
            ),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(Port)
    @_do_fill.register(Node)
    def _(self, value, path, ref_node=None):
        return {
            "token": self._maybe_reuse_value(
                value.full_name, self._name_token, ref_node=ref_node
            ),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(ModulatorType)
    def _(self, mod_type, path, ref_node=None):
        return {
            "token": self._maybe_reuse_value(
                mod_type.name, self._name_token, ref_node=ref_node
            ),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(int)
    @_do_fill.register(np.integer)
    def _(self, value, path, ref_node=None):
        value = int(value)
        if value < 0:
            return self._fill(FUNCTIONS["neg"](abs(value)), path, ref_node=ref_node)

        return {
            "token": self._maybe_reuse_value(
                value, self._number_token, ref_node=ref_node
            ),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(float)
    @_do_fill.register(np.floating)
    def _(self, value, path, ref_node=None):
        value = float(value)
        if value < 0:
            return self._fill(FUNCTIONS["neg"](abs(value)), path, ref_node=ref_node)

        return {
            "token": self._maybe_reuse_value(
                value, self._number_token, ref_node=ref_node
            ),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(complex)
    def _(self, value, path, ref_node=None):
        real = value.real
        imag = value.imag

        if not real:
            cplx = complex(f"{abs(imag)}j")
            if imag < 0:
                return self._fill(FUNCTIONS["neg"](cplx), path, ref_node=ref_node)
            return {
                "token": self._maybe_reuse_value(
                    cplx, self._number_token, ref_node=ref_node
                ),
                "type": KatNodeType.VALUE,
            }
        elif not imag:
            if real < 0:
                return self._fill(FUNCTIONS["neg"](abs(real)), path, ref_node=ref_node)
            return {
                "token": self._maybe_reuse_value(
                    real, self._number_token, ref_node=ref_node
                ),
                "type": KatNodeType.VALUE,
            }
        else:
            if real < 0:
                real = FUNCTIONS["neg"](abs(real))
            binop = OPERATORS["__add__"] if imag >= 0 else OPERATORS["__sub__"]
            return self._fill(
                binop(real, complex(f"{abs(imag)}j")), path, ref_node=ref_node
            )

    @_do_fill.register(str)
    def _(self, value, path, ref_node=None):
        if value in self.spec.keywords:
            factory = self._name_token
        else:
            factory = self._string_token
        return {
            "token": self._maybe_reuse_value(value, factory, ref_node=ref_node),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(bool)
    @_do_fill.register(np.bool_)
    def _(self, value, path, ref_node=None):
        return {
            "token": self._maybe_reuse_value(
                "true" if value else "false", self._name_token, ref_node=ref_node
            ),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(type(None))
    def _(self, value, path, ref_node=None):
        return {
            "token": self._maybe_reuse_value(None, self._none_token, ref_node=ref_node),
            "type": KatNodeType.VALUE,
        }

    @_do_fill.register(Iterable)
    def _(self, array, path, ref_node=None):
        extra_tokens = []
        extra_tokens.append(self._use_token(self._literal_token("[")))
        extra_tokens.extend(
            self._fill_inline_function_args(array, path, ref_node=ref_node)
        )
        extra_tokens.append(self._use_token(self._literal_token("]")))
        return {"type": KatNodeType.ARRAY, "extra_tokens": extra_tokens}

    @_do_fill.register(Constant)
    def _(self, constant, path, ref_node=None):
        return self._fill(constant.eval(), path, ref_node=ref_node)

    @_do_fill.register(Operation)
    def _(self, operation, path, ref_node=None):
        op = operation.name
        extra_tokens = []

        def make_arg(argument, order):
            argument_path = self.graph.item_node_name(order, path)
            self._fill(argument, argument_path, ref_node=ref_node)
            self.graph.add_edge(
                argument_path, path, type=KatEdgeType.ARGUMENT, order=order
            )

        if op in self.spec.binary_operators:
            assert len(operation.args) == 2
            extra_tokens.append(self._use_token(self._literal_token("(")))
            make_arg(operation.args[0], 0)
            token = self._use_token(self._literal_token(operation.name))
            nodetype = KatNodeType.EXPRESSION
            make_arg(operation.args[1], 1)
            extra_tokens.append(self._use_token(self._literal_token(")")))
        elif unary_op := self.UNARY_OPERATORS.get(op):
            token = self._use_token(self._literal_token(unary_op))
            nodetype = KatNodeType.FUNCTION
            make_arg(operation.args[0], 0)
        elif op in self.spec.expression_functions:
            token = self._use_token(self._name_token(operation.name))
            nodetype = KatNodeType.FUNCTION
            extra_tokens.append(self._use_token(self._literal_token("(")))
            for order, argument in enumerate(operation.args):
                if order > 0:
                    extra_tokens.append(self._use_token(self._literal_token(",")))
                    extra_tokens.append(self._use_token(self._space_token()))
                make_arg(argument, order)
            extra_tokens.append(self._use_token(self._literal_token(")")))
        else:
            raise NotImplementedError(f"don't know how to handle operation '{op}'")

        return {"token": token, "type": nodetype, "extra_tokens": extra_tokens}

    def _maybe_reuse_value(self, value, factory, ref_node=None):
        """Reuse reference value at `ref_node` if it matches `value`, otherwise create a
        new token using `factory`.

        Returns
        -------
        :class:`.KatToken`
            The token.
        """
        if self.ref_graph and ref_node:
            data = self.ref_graph.nodes[ref_node]

            # The originally parsed string.
            ref_value = data["token"].raw_value

            if value == data["token"].value:  # NOT raw value!
                LOGGER.debug(f"value ({repr(ref_value)}) unchanged")
                return self._reuse_token(data["token"])
            else:
                LOGGER.debug(f"value changed from {repr(ref_value)} to {repr(value)})")

        return self._use_token(factory(value))

    def _maybe_reuse_extras(self, extras, predicate=None):
        """Reuse tokens in `extras` in order while `predicate` is met.

        The `extras` object passed in is mutated by this method.

        Yields
        ------
        :class:`.KatToken`
            Reused extra token.
        """
        if not self.ref_graph or not extras:
            return

        if not predicate:
            predicate = lambda _: True

        while extras:
            if not predicate(extras[0]):
                break
            yield self._reuse_token(extras.pop(0))

    def _use_token(self, token):
        """Put a copy of `token` at the current position, updating the current position
        to the end of the token."""
        out = token.to_new_position(self.position)
        LOGGER.debug(f"adding token {out} @ {out.bounds}")

        if nlines := token.raw_value.count("\n"):
            self.position = KatCoordinate(self.lineno + nlines, 1)
        else:
            self.position = out.stop

        return out

    def _reuse_token(self, token, reused=False):
        LOGGER.debug(f"reusing reference token {token} originally @ {token.bounds}")
        return self._use_token(token)

    def _name_token(self, value):
        return KatToken(0, 0, len(value), "NAME", value)

    def _space_token(self, length=1):
        return KatWhitespaceToken(0, 0, length, "WHITESPACE", " " * length)

    def _number_token(self, value):
        value = str(value)
        return KatNumberToken(0, 0, len(value), "NUMBER", value)

    def _string_token(self, value):
        value = repr(value)
        return KatStringToken(0, 0, len(value), "STRING", value)

    def _none_token(self, value):
        assert value is None
        value = "none"
        return KatNoneToken(0, 0, len(value), "NONE", value)

    def _literal_token(self, literal):
        return KatToken(0, 0, len(literal), self.LITERAL_MAP[literal], literal)

    def _newline_token(self, count=1):
        value = "\n" * count
        return KatToken(0, 0, len(value), "NEWLINE", value)

    def _fill_function(self, adapter, arguments, path, **kwargs):
        # Ignore default values unless they were explicitly defined in the reference.
        if (
            not self.function_defaults
            # and arg not in ref_kwargs
            and all(dump_param.is_default for dump_param in arguments.values())
        ):
            LOGGER.debug(
                f"ignoring function {repr(adapter.full_name)} as its parameters are "
                f"set to their default values (set `function_defaults` to change this "
                f"behaviour)"
            )
            return

        extra_tokens = []
        token = self._use_token(self._name_token(adapter.full_name))
        extra_tokens.append(self._use_token(self._literal_token("(")))
        extra_tokens.extend(self._fill_function_args(arguments, path, **kwargs))
        extra_tokens.append(self._use_token(self._literal_token(")")))

        return {
            "token": token,
            "type": KatNodeType.FUNCTION,
            "extra_tokens": extra_tokens,
        }

    def _fill_element_args(self, parameters, path, ref_node=None, **kwargs):
        """Fill element directive arguments."""
        ref_args, ref_kwargs = self._directive_ref_args(parameters, ref_node)
        arg_map, kwarg_map = self._deal_dump_parameters(
            parameters,
            prefer_keywords=self.prefer_keywords,
            ref_args=ref_args,
            ref_kwargs=ref_kwargs,
        )

        return self._fill_delimited_args(
            arg_map,
            kwarg_map,
            path,
            extra_handler=self._handle_element_arg_extras,
            ref_args=ref_args,
            ref_kwargs=ref_kwargs,
            **kwargs,
        )

    def _fill_function_args(self, parameters, path, ref_node=None, **kwargs):
        """Fill function directive arguments."""
        ref_args, ref_kwargs = self._directive_ref_args(parameters, ref_node)
        arg_map, kwarg_map = self._deal_dump_parameters(
            parameters,
            prefer_keywords=self.prefer_keywords,
            ref_args=ref_args,
            ref_kwargs=ref_kwargs,
        )

        return self._fill_delimited_args(
            arg_map,
            kwarg_map,
            path,
            extra_handler=self._handle_functional_arg_extras,
            ref_args=ref_args,
            ref_kwargs=ref_kwargs,
            **kwargs,
        )

    def _fill_inline_function_args(self, items, path, ref_node=None, **kwargs):
        """Fill inline function arguments, e.g. those of an array or expression
        function.

        Inline functions always use positional arguments.
        """
        # The function filler expects a dict. Give each item a key that can be used to
        # determine whether a reference item exists.
        items = {index: item for index, item in enumerate(items)}

        # Expression functions always use positional arguments.
        return self._fill_delimited_args(
            items, {}, path, extra_handler=self._handle_functional_arg_extras, **kwargs
        )

    def _directive_ref_args(self, parameters, ref_node):
        ref_args = {}
        ref_kwargs = {}

        # Check if any of the originally parsed arguments are still present.
        if ref_node:
            ref_arguments = self.ref_graph.sorted_dependent_argument_nodes(
                ref_node, data=True
            )

            directive_name = self.ref_graph.nodes[ref_node]["token"].raw_value
            adapter = self.spec.directives[directive_name]

            for position, (node, data) in enumerate(ref_arguments, start=1):
                if key_token := data.get("key_token"):
                    # This is a keyword argument.
                    name = key_token.raw_value
                    if name in parameters:
                        LOGGER.debug(
                            f"reference keyword argument {repr(name)} still present"
                        )
                        ref_kwargs[name] = node, data
                else:
                    # This is a positional argument. Figure out the name.
                    name = self.ref_graph.argument_name(node, adapter)
                    if name in parameters:
                        LOGGER.debug(
                            f"reference positional argument {repr(name)} (position "
                            f"{position}) still present"
                        )
                        ref_args[name] = node, data

        return ref_args, ref_kwargs

    def _deal_dump_parameters(
        self, parameters, prefer_keywords, ref_args=None, ref_kwargs=None
    ):
        """Split mapping of parameters to :class:`.DumpParameter` in `parameters` into
        positional and keyword argument mappings depending on `prefer_keywords`."""
        positional_args = {}
        keyword_args = {}

        if ref_args is None:
            ref_args = {}
        if ref_kwargs is None:
            ref_kwargs = {}

        for arg, dump_param in parameters.items():
            if dump_param.kind is SigParameter.POSITIONAL_ONLY:
                positional_args[arg] = dump_param
            elif dump_param.kind is SigParameter.KEYWORD_ONLY:
                # Ignore default values unless they were explicitly defined in the
                # reference.
                if (
                    not self.keyword_defaults
                    and arg not in ref_kwargs
                    and dump_param.is_default
                ):
                    LOGGER.debug(
                        f"ignoring keyword-only argument {repr(arg)} as it is set to "
                        f"its default value (set `keyword_defaults` to change this "
                        f"behaviour)"
                    )
                    continue

                keyword_args[arg] = dump_param
            elif dump_param.kind is SigParameter.POSITIONAL_OR_KEYWORD:
                # If the arg was previously parsed with a certain style, use that.
                # Otherwise use the preferred form. Furthermore, ignore default values
                # unless they were explicitly defined in the reference.
                if arg in ref_args:
                    keyword = False
                elif arg in ref_kwargs:
                    keyword = True
                else:
                    if not self.keyword_defaults and dump_param.is_default:
                        LOGGER.debug(
                            f"ignoring argument {repr(arg)} as it is set to its "
                            f"default value (set `keyword_defaults` to change this "
                            f"behaviour)"
                        )
                        continue

                    keyword = prefer_keywords

                if keyword:
                    keyword_args[arg] = dump_param
                else:
                    positional_args[arg] = dump_param
            else:
                raise RuntimeError(f"don't know how to handle {repr(dump_param.kind)}")

        return positional_args, keyword_args

    def _fill_delimited_args(
        self,
        positional_args,
        keyword_args,
        path,
        extra_handler,
        ref_args=None,
        ref_kwargs=None,
        ref_extras=None,
    ):
        """Fill arguments, either generating new or reusing existing delimiters.

        If `ref_node` is given, the tokens at this node are reused if unchanged,
        otherwise those that have changed are generated anew with default formatting.
        """
        if ref_args is None:
            ref_args = {}
        if ref_kwargs is None:
            ref_kwargs = {}

        LOGGER.debug(
            f"Fill delimited argument inputs: {positional_args=}, {keyword_args=}, "
            f"{ref_args=}, {ref_kwargs=}"
        )

        extra_tokens = []
        order = 0

        # Fill positional arguments.
        for name, value in positional_args.items():
            ref_node = None
            delim_args = {}
            delim_args["order"] = order

            if name in ref_args:
                # Fill conforming to original style.
                node, data = ref_args[name]
                delim_args["until_token"] = _first_token(data)
                delim_args["ref_extras"] = ref_extras
                ref_node = node

            # Reuse any extra tokens specified in the argument's parent up until
            # `token`, ensuring there is a delimiter.
            extra_tokens.extend(extra_handler(**delim_args))

            self._fill_arg(value, order, path, ref_node=ref_node)
            order += 1

        # Fill keyword arguments.
        for name, value in keyword_args.items():
            ref_node = None
            delim_args = {}
            delim_args["order"] = order

            if name in ref_kwargs:
                # Fill conforming to original style.
                node, data = ref_kwargs[name]
                delim_args["until_token"] = _first_token(data)
                delim_args["ref_extras"] = ref_extras
                ref_node = node

            # Reuse any extra tokens specified in the argument's parent up until
            # `token`, ensuring there is a delimiter.
            extra_tokens.extend(extra_handler(**delim_args))

            self._fill_kwarg(name, value, order, path, ref_node=ref_node)
            order += 1

        return extra_tokens

    def _fill_arg(self, value, order, path, ref_node=None):
        argument_path = self.graph.item_node_name(order, path)
        self._fill(value, argument_path, ref_node=ref_node)
        self.graph.add_edge(argument_path, path, type=KatEdgeType.ARGUMENT, order=order)

    def _fill_kwarg(self, key, value, order, path, ref_node=None):
        if ref_node:
            data = self.ref_graph.nodes[ref_node]

            # Reuse the key and '='.
            key_token = self._reuse_token(data["key_token"])
            extra_tokens = [self._reuse_token(tok) for tok in data["extra_tokens"]]
        else:
            key_token = self._use_token(self._name_token(key))
            extra_tokens = [self._use_token(self._literal_token("="))]

        argument_path = self.graph.item_node_name(order, path)
        self._fill(
            value,
            argument_path,
            key_token=key_token,
            extra_tokens=extra_tokens,
            ref_node=ref_node,
        )
        self.graph.add_edge(argument_path, path, type=KatEdgeType.ARGUMENT, order=order)

    def _handle_script_arg_extras(self, order, until_token=None, ref_extras=None):
        """Yield element style extras, ensuring at least one delimiter is present,
        creating it if necessary."""
        has_delimiter = False

        if until_token and ref_extras:
            for extra in self._maybe_reuse_extras(
                ref_extras, predicate=lambda extra: extra.start < until_token.start
            ):
                if extra.type == "NEWLINE":
                    has_delimiter = True

                # Don't call _reuse_token because _maybe_reuse_extras does it already.
                yield extra

        # Only prepend a delimiter if this isn't the first argument.
        if order > 0 and not has_delimiter:
            yield self._use_token(self._newline_token())

    def _handle_element_arg_extras(self, order, until_token=None, ref_extras=None):
        """Yield element style extras, ensuring at least one delimiter is present,
        creating it if necessary."""
        has_delimiter = False

        if until_token and ref_extras:
            for extra in self._maybe_reuse_extras(
                ref_extras, predicate=lambda extra: extra.start < until_token.start
            ):
                if extra.type == "WHITESPACE":
                    has_delimiter = True

                # Don't call _reuse_token because _maybe_reuse_extras does it already.
                yield self._reuse_token(extra)

        # Always prepend a delimiter because the whitespace between the name and first
        # argument is not added by the element filler.
        if not has_delimiter:
            yield self._use_token(self._space_token())

    def _handle_functional_arg_extras(self, order, until_token=None, ref_extras=None):
        """Yield functional style extras, ensuring at least one delimiter is present,
        creating it if necessary."""
        has_delimiter = False

        if until_token and ref_extras:
            for extra in self._maybe_reuse_extras(
                ref_extras, predicate=lambda extra: extra.start < until_token.start
            ):
                if extra.type == "COMMA":
                    has_delimiter = True

                # Don't call _reuse_token because _maybe_reuse_extras does it already.
                yield self._reuse_token(extra)

        # Only prepend a delimiter if this isn't the first argument.
        if order > 0 and not has_delimiter:
            yield self._use_token(self._literal_token(","))
            yield self._use_token(self._space_token())


class KatUnfiller:
    """KatGraph to kat script."""

    def unfill(self, node, graph):
        fobj = StringIO()
        self.unfill_file(fobj, node, graph)
        fobj.seek(0)
        return fobj.read()

    def unfill_file(self, fobj, node, graph):
        production = self.production(node, graph)
        unparser = KatUnparser()
        unparser.unparse_file(fobj, production)

    def production(self, node, graph):
        data = graph.nodes[node]
        nodetype = data["type"]

        # Create any dependent arguments.
        arguments = scriptsorted(
            [
                self.production(argument_node, graph)
                for argument_node in graph.dependent_argument_nodes(node)
            ]
        )
        # Grab any extra tokens.
        extra = scriptsorted(data.get("extra_tokens", []))

        # Detect kwargs.
        kwarg_extra = None
        if "key_token" in data:
            # Extract the equals token out of extra.
            equals = next(filter(lambda item: item.type == "EQUALS", extra))
            extra.remove(equals)
            kwarg_extra = [equals]

        if nodetype in KatNodeType.GENERATOR_TERMINAL_NODES:
            value = data["token"]
        elif nodetype == KatNodeType.ROOT:
            value = KatScript(arguments=arguments, extra=extra)
        elif nodetype == KatNodeType.ELEMENT:
            value = KatElement(
                directive=data["token"],
                arguments=arguments,
                extra=extra,
                name=data.get("name_token"),
            )
        elif nodetype == KatNodeType.FUNCTION:
            value = KatFunction(
                directive=data["token"], arguments=arguments, extra=extra
            )
        elif nodetype == KatNodeType.GROUPED_EXPRESSION:
            value = KatGroupedExpression(arguments=arguments, extra=extra)
        elif nodetype == KatNodeType.EXPRESSION:
            value = KatExpression(
                operator=data["token"], arguments=arguments, extra=extra
            )
        elif nodetype == KatNodeType.ARRAY:
            value = KatArray(arguments=arguments, extra=extra)
        else:
            raise RuntimeError(f"don't know how to generate '{nodetype}'")

        # Detect kwargs.
        if kwarg_extra:
            value = KatKwarg(key=data["key_token"], value=value, extra=kwarg_extra)

        return value


class KatUnparser:
    """TokenContainer to kat script."""

    def unparse(self, container):
        fobj = StringIO()
        self.unparse_file(fobj, container)
        fobj.seek(0)
        return fobj.read()

    def unparse_file(self, fobj, container):
        untokenizer = KatUntokenizer()
        untokenizer.untokenize_file(fobj, container.sorted_tokens)


class KatUntokenizer:
    """Token to kat script."""

    def untokenize(self, tokens):
        fobj = StringIO()
        self.untokenize_file(fobj, tokens)
        fobj.seek(0)
        return fobj.read()

    def untokenize_file(self, fobj, tokens):
        for token in tokens:
            fobj.write(token.raw_value)


class KatSyntaxUnparser:
    """Unparser for kat script meta-language."""

    def __init__(self, spec=None):
        self.unbuilder = KatUnbuilder(spec=spec)

    def syntax(self, directive, optional_as_positional=False):
        """Get syntax for `directive`.

        Parameters
        ----------
        directive : str
            The directive to generate syntax for.

        optional_as_positional : bool, optional
            Show optional parameters in positional form rather than keyword form.
            Defaults to False.

        Returns
        -------
        str
            The syntax for `directive`.

        Raises
        ------
        ValueError
            If `directive` is not recognised as a valid KatScript directive in `spec`.
        """
        from finesse.script.adapter import (
            ElementAdapter,
            CommandAdapter,
            AnalysisAdapter,
        )

        try:
            adapter = self.spec.directives[directive]
        except KeyError as e:
            raise ValueError(f"directive '{directive}' not recognised") from e

        args, has_var_positional, has_var_keyword = self._arguments(
            adapter, optional_as_positional
        )

        if isinstance(adapter, ElementAdapter):
            if has_var_positional:
                args.append("{arg1{ arg2{ ...}}}")
            if has_var_keyword:
                args.append("{kwarg1=value{ kwarg2=value{ ...}}}")

            return f"{directive} {' '.join(arg for arg in args)}"
        elif isinstance(adapter, (CommandAdapter, AnalysisAdapter)):
            if has_var_positional:
                args.append("{arg1{, arg2{, ...}}}")
            if has_var_keyword:
                args.append("{kwarg1=value{, kwarg2=value{, ...}}}")

            return f"{directive}({', '.join(arg for arg in args)})"
        else:
            raise ValueError(f"unrecognised adapter type '{type(adapter)}'")

    def _arguments(self, adapter, optional_as_positional):
        args = []
        has_var_positional = False
        has_var_keyword = False

        for arg, parameter in adapter.call_signature().parameters.items():
            if parameter.kind == SigParameter.VAR_POSITIONAL:
                # This is the *args variable argument.
                has_var_positional = True
            elif parameter.kind == SigParameter.VAR_KEYWORD:
                # This is the **kwargs variable argument.
                has_var_keyword = True
            else:
                # Generate real kat script for the default value.
                pos_value = arg

                if parameter.default is parameter.empty:
                    # The parameter does not have a default.
                    key_value = arg
                else:
                    default = self.unbuilder.unbuild(parameter.default)
                    key_value = f"{arg}={default}"

                if parameter.kind == SigParameter.POSITIONAL_ONLY:
                    args.append(pos_value)
                elif parameter.kind == SigParameter.KEYWORD_ONLY:
                    args.append(key_value)
                else:
                    if optional_as_positional:
                        args.append(pos_value)
                    else:
                        args.append(key_value)

        return args, has_var_positional, has_var_keyword

    @property
    def spec(self):
        return self.unbuilder.spec
