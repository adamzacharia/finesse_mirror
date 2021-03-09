import logging
from io import StringIO
from inspect import Parameter as SigParameter
from functools import singledispatchmethod

from ..model import Model
from ..element import ModelElement
from ..parameter import Parameter
from ..symbols import OPERATORS, Operation, Constant
from .containers import (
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
from .graph import KatNodeType, KatEdgeType, KatGraph
from .util import scriptsorted, merge_attributes


LOGGER = logging.getLogger(__name__)


class KatUnbuilder:
    """Model to kat script."""

    # Model element types not dumped.
    IGNORED_ELEMENTS = [
        "Fsig",  # Models always contain an Fsig. The actual value is dumped as a command.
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
        self._lineno = None
        self._index = None

    def unbuild(self, model):
        fobj = StringIO()
        self.unbuild_file(fobj, model)
        fobj.seek(0)
        return fobj.read()

    def unbuild_file(self, fobj, model):
        self.graph = KatGraph()
        self._lineno = 1
        self._index = 1
        self._fill(model, self.graph.ROOT_NODE_NAME)

        unfiller = KatUnfiller()
        unfiller.unfill_file(fobj, self.graph.ROOT_NODE_NAME, self.graph)

    def _fill(self, value, path, **attributes):
        assert path not in self.graph
        attributes = merge_attributes(
            attributes, self._item_node_attributes(value, path)
        )
        self.graph.add_node(path, **attributes)

        # elif isinstance(value, ParameterRef):
        #     value = f"&{value.name}"
        # elif isinstance(value, (components.Port, components.Node)):
        #     value = value.full_name
        # elif isinstance(value, symbols.Constant):
        #     # Convert constant to kat script equivalent.
        #     value = constant_name(value)
        # elif isinstance(value, symbols.Operation):
        #     # This is an Operation.
        #     sargs = (
        #         self.katify_value(arg, full=full, indent_level=indent_level)
        #         for arg in value.args
        #     )

        #     if value.name in self.operators:
        #         # This is an operation in the form x*y. Add brackets to ensure precedence is
        #         # respected.
        #         value = "(" + f"{value.name}".join(sargs) + ")"
        #     else:
        #         # This is a function in the form func(...).
        #         sarglist = ", ".join(sargs)
        #         value = f"{value.name}({sarglist})"
        # elif isinstance(value, actions.Action):
        #     adapter = self.adapter_by_type(value.__class__)
        #     value = adapter.script(value, full=full, indent_level=indent_level + 1)
        # elif isinstance(value, Iterable):
        #     # Call recursively until we get a string. This will stringify lists, numpy arrays, etc.
        #     piecelist = ", ".join(
        #         self.katify_value(piece, full=full, indent_level=indent_level)
        #         for piece in value
        #     )
        #     value = f"[{piecelist}]"

        return attributes

    @singledispatchmethod
    def _item_node_attributes(self, item, path):
        """Get the attributes for `item` to be added to the corresponding node."""
        raise NotImplementedError(
            f"don't know how to handle an item with type '{item.__class__.__name__}'"
        )

    @_item_node_attributes.register(Model)
    def _(self, model, path):
        extra_tokens = []
        order = 0

        for element in model.elements.values():
            element_type = element.__class__.__name__
            if element_type in self.IGNORED_ELEMENTS:
                LOGGER.debug(f"skipping filling of ignored element type {element_type}")
                continue

            element_path = self.graph.item_node_name(order, path)
            self._fill(element, element_path)
            self.graph.add_edge(
                element_path, path, type=KatEdgeType.ARGUMENT, order=order
            )

            order += 1

        return {"type": KatNodeType.ROOT, "extra_tokens": extra_tokens}

    @_item_node_attributes.register(ModelElement)
    def _(self, element, path):
        adapter = self.spec.element_adapter_by_type(type(element))
        signature = adapter.proxy_signature

        extra_tokens = []
        token = self._name_token(adapter.full_name)
        extra_tokens.append(self._space_token())
        name_token = self._name_token(element.name)

        arguments = {}
        for arg, param in signature.parameters.items():
            try:
                # Try to get the attribute value.
                arguments[param.name] = getattr(element, param.name)
            except AttributeError as e:
                if param.kind not in (
                    SigParameter.VAR_POSITIONAL,
                    SigParameter.VAR_KEYWORD,
                ):
                    raise

                raise RuntimeError(
                    f"Adapter '{adapter}' defines variadic argument '{param.name}' but the "
                    f"corresponding element {element!r} has no attribute {param.name}. This "
                    f"attribute is required in order to allow generation of kat script. "
                    f"Alternatively, an `arg_proxy_map` can be specified in the adapter "
                    f"constructor to define a proxy attribute to use instead of '{param.name}'."
                ) from e

        if arguments:
            for order, (key, value) in enumerate(arguments.items()):
                # Add a space.
                extra_tokens.append(self._space_token())

                key_token = self._name_token(key)
                equals_token = self._literal_token("=")
                argument_path = self.graph.item_node_name(order, path)
                self._fill(
                    value,
                    argument_path,
                    key_token=key_token,
                    extra_tokens=[equals_token],
                )
                self.graph.add_edge(
                    argument_path, path, type=KatEdgeType.ARGUMENT, order=order
                )

        self._lineno += 1

        return {
            "token": token,
            "name_token": name_token,
            "type": KatNodeType.ELEMENT,
            "extra_tokens": extra_tokens,
        }

    @_item_node_attributes.register(Parameter)
    def _(self, parameter, path):
        return self._fill(parameter.value, path)

    @_item_node_attributes.register(int)
    @_item_node_attributes.register(float)
    def _(self, value, path):
        if value < 0:
            return self._fill(OPERATORS["neg"](value), path)
        return {"token": self._number_token(value), "type": KatNodeType.VALUE}

    @_item_node_attributes.register(complex)
    def _(self, value, path):
        real = value.real
        imag = value.imag

        if not real:
            cplx = complex(f"{abs(imag)}j")
            if imag < 0:
                return self._fill(OPERATORS["neg"](cplx), path)
            return {"token": self._number_token(cplx), "type": KatNodeType.VALUE}
        elif not imag:
            if real < 0:
                return self._fill(OPERATORS["neg"](abs(real)), path)
            return {"token": self._number_token(real), "type": KatNodeType.VALUE}
        else:
            if real < 0:
                real = OPERATORS["neg"](abs(real))
            binop = OPERATORS["__add__"] if imag >= 0 else OPERATORS["__sub__"]
            return self._fill(binop(real, self._number_token(f"{abs(imag)}j")), path)

    @_item_node_attributes.register(str)
    def _(self, value, path):
        if value in self.spec.keywords:
            value = self._name_token(value)
        else:
            value = self._string_token(value)
        return {"token": value, "type": KatNodeType.VALUE}

    @_item_node_attributes.register(bool)
    def _(self, value, path):
        return {
            "token": self._name_token("true" if value else "false"),
            "type": KatNodeType.VALUE,
        }

    @_item_node_attributes.register(type(None))
    def _(self, value, path):
        return {"token": self._none_token(), "type": KatNodeType.VALUE}

    @_item_node_attributes.register(Constant)
    def _(self, constant, path):
        return self._fill(constant.eval(), path)

    @_item_node_attributes.register(Operation)
    def _(self, operation, path):
        op = operation.name
        extra_tokens = []

        def make_arg(argument, order):
            argument_path = self.graph.item_node_name(order, path)
            self._fill(argument, argument_path)
            self.graph.add_edge(
                argument_path, path, type=KatEdgeType.ARGUMENT, order=order
            )

        if op in self.spec.binary_operators:
            assert len(operation.args) == 2
            make_arg(operation.args[0], 0)
            token = self._literal_token(operation.name)
            nodetype = KatNodeType.EXPRESSION
            make_arg(operation.args[1], 1)
        elif unary_op := self.UNARY_OPERATORS.get(op):
            token = self._literal_token(unary_op)
            nodetype = KatNodeType.FUNCTION
            make_arg(operation.args[0], 0)
        elif op in self.spec.expression_functions:
            token = self._literal_token(unary_op)
            nodetype = KatNodeType.FUNCTION
            extra_tokens.append(self._literal_token("("))
            for order, argument in enumerate(op.args):
                if order > 0:
                    extra_tokens.append(self._literal_token(","))
                    extra_tokens.append(self._space_token())
                make_arg(argument, order)
            extra_tokens.append(self._literal_token(")"))
        else:
            raise NotImplementedError(f"don't know how to handle operation '{op}'")

        return {"token": token, "type": nodetype, "extra_tokens": extra_tokens}

    def _token(self, type, raw_value, tokcls=None):
        if tokcls is None:
            tokcls = KatToken

        start_index = self._index
        self._index += len(raw_value)
        stop_index = self._index

        return tokcls(self._lineno, start_index, stop_index, type, raw_value)

    def _name_token(self, value):
        return self._token("NAME", value)

    def _space_token(self, length=1):
        return self._token("WHITESPACE", " " * length, tokcls=KatWhitespaceToken)

    def _number_token(self, value):
        return self._token("NUMBER", str(value), tokcls=KatNumberToken)

    def _string_token(self, value):
        return self._token("STRING", repr(value), tokcls=KatStringToken)

    def _none_token(self):
        return self._token("NONE", "none", tokcls=KatNoneToken)

    def _literal_token(self, literal):
        return self._token(self.LITERAL_MAP[literal], literal)


class KatUnfiller:
    """KatGraph to kat script."""

    def unfill(self, node, graph):
        fobj = StringIO()
        self.unfill_file(fobj, node, graph)
        fobj.seek(0)
        return fobj.read()

    def unfill_file(self, fobj, node, graph):
        unparser = KatUnparser()
        unparser.unparse_file(fobj, self.production(node, graph))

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
        if "key_token" in data:
            value = KatKwarg(
                key=data["key_token"], value=value, extra=data["extra_tokens"]
            )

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

    def syntax(self, adapter):
        from finesse.script.adapter import (
            ElementAdapter,
            CommandAdapter,
            AnalysisAdapter,
        )

        name = adapter.full_name
        args, has_var_positional, has_var_keyword = self._arguments(adapter)

        if isinstance(adapter, ElementAdapter):
            argsyntax = " ".join(arg for arg in args)

            if has_var_positional:
                argsyntax += " {arg1{ arg2{ ...}}}"
            if has_var_keyword:
                argsyntax += " {kwarg1=value{ kwarg2=value{ ...}}}"

            return f"{name} {argsyntax}"
        elif isinstance(adapter, (CommandAdapter, AnalysisAdapter)):
            argsyntax = ", ".join(arg for arg in args)

            if has_var_positional:
                argsyntax += " {arg1{, arg2{, ...}}}"
            if has_var_keyword:
                argsyntax += " {kwarg1=value{, kwarg2=value{, ...}}}"

            return f"{name}({argsyntax})"
        else:
            raise ValueError(f"unrecognised adapter type '{type(adapter)}'")

    def _arguments(self, adapter, optional_as_positional=False):
        from inspect import Parameter as SigParameter

        args = []
        has_var_positional = False
        has_var_keyword = False

        for arg, parameter in adapter.proxy_signature.parameters.items():
            if parameter.kind == SigParameter.VAR_POSITIONAL:
                # This is the *args variable argument.
                has_var_positional = True
            elif parameter.kind == SigParameter.VAR_KEYWORD:
                # This is the **kwargs variable argument.
                has_var_keyword = True
            else:
                # FIXME: properly katify the value here.
                default = parameter.default

                pos_value = arg

                if parameter.default is parameter.empty:
                    # The parameter does not have a default.
                    key_value = arg
                else:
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
