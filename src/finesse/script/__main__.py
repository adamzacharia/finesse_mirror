"""Kat script command line interface"""

from collections import defaultdict

import click

from .. import __version__, PROGRAM
from ..cli import (
    KatState,
    input_file_argument,
    graph_layout_argument,
    graphviz_option,
    verbose_option,
    quiet_option,
    debug_option,
    log_exclude_option,
)
from .exceptions import KatScriptError


BOUND_WIDTH = 18


def plot_graph(
    state,
    network,
    layout,
    node_labels=True,
    node_attrs=True,
    edge_attrs=True,
    graphviz=False,
):
    import matplotlib.pyplot as plt
    from finesse.plotting.graph import plot_nx_graph, plot_graphviz

    if graphviz:
        try:
            plot_graphviz(network, layout)
        except ImportError as e:
            state.print_error("Graphviz is not installed", e)
    else:
        # Assign unique colour per node type.
        cycler = iter(plt.rcParams["axes.prop_cycle"].by_key()["color"])
        node_type_colors = defaultdict(lambda: next(cycler))
        node_colors = [
            node_type_colors[node_type]
            for node, node_type in network.nodes(data="type")
        ]

        plot_nx_graph(
            network,
            layout,
            node_labels=node_labels,
            node_attrs=node_attrs,
            edge_attrs=edge_attrs,
            node_color=node_colors,
        )


@click.group(help="Kat script interface.")
@click.version_option(version=__version__, prog_name=PROGRAM)
@click.pass_context
def kat_script(ctx):
    pass


@kat_script.command()
@input_file_argument
@click.option("--raw", is_flag=True, default=False, help="Show raw tokens.")
@click.option(
    "--errors/--no-errors",
    "errors",
    is_flag=True,
    default=True,
    help="Show token errors.",
)
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def tokenize(ctx, input_file, raw, errors):
    """Tokenize a Finesse script."""

    from .tokenizer import KatTokenizer

    def print_tokens(tokens):
        for token in tokens:
            value = repr(token) if raw else str(token)
            state.print(f"{token.bounds!s:>{BOUND_WIDTH}} {value}")

    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    tokenizer = KatTokenizer(raise_exceptions=errors)

    try:
        tokens = list(tokenizer.tokenize_file(input_file))
    except KatScriptError as e:
        state.print_error(e)

    state.print("Tokens:")
    print_tokens(tokens)


@kat_script.command()
@input_file_argument
@click.option("--raw", is_flag=True, default=False, help="Show raw parsed productions.")
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def parse(ctx, input_file, raw):
    """Parse a Finesse script and display items."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    from .parser import KatParser

    parser = KatParser()

    try:
        script = parser.parse_file(input_file)
    except KatScriptError as e:
        state.print_error(e)

    state.print("Statements:")
    if script.arguments:
        for item in script.arguments:
            value = repr(item) if raw else str(item)
            state.print(f"{item.bounds!s:>{BOUND_WIDTH}} {value}")
    else:
        state.print("*none*")
    state.print()
    state.print("Extra tokens:")
    if script.extra:
        for extra in script.extra:
            if raw:
                state.print(repr(extra))
            else:
                state.print(f"{extra.bounds!s:>{BOUND_WIDTH}} {extra}")
    else:
        state.print("*none*")


@kat_script.command()
@input_file_argument
@click.option(
    "--resolve/--no-resolve",
    is_flag=True,
    default=True,
    help="Resolve model references.",
)
@click.option(
    "--compile/--no-compile",
    "compile_",
    is_flag=True,
    default=True,
    help="Compile the model.",
)
@click.option("--graph", is_flag=True, default=False, help="Show graph.")
@click.option(
    "--dump-graph", is_flag=True, default=False, help="Dump the graph to GML markup."
)
@click.option(
    "--build-order-nodes",
    is_flag=True,
    default=False,
    help="Show only the build order nodes.",
)
@click.option("--node-labels", is_flag=True, default=True, help="Show node labels.")
@click.option(
    "--node-attr",
    multiple=True,
    help=(
        "Show node attribute. Can be specified multiple times. If not specified, all attributes "
        "are shown."
    ),
)
@click.option(
    "--edge-attr",
    multiple=True,
    help=(
        "Show edge attribute. Can be specified multiple times. If not specified, all attributes "
        "are shown."
    ),
)
@graph_layout_argument
@graphviz_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def build(
    ctx,
    input_file,
    resolve,
    compile_,
    graph,
    dump_graph,
    build_order_nodes,
    node_labels,
    node_attr,
    edge_attr,
    layout,
    graphviz,
):
    """Parse a Finesse script and display statements."""
    from .builder import KatBuilder

    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    builder = KatBuilder()

    model = builder.build_file(input_file, resolve=resolve, compile_=compile_)

    if model:
        state.print(model.info())

    if graph:
        view_graph = (
            builder.graph.root_directive_graph() if build_order_nodes else builder.graph
        )

        if dump_graph:
            from finesse.utilities import stringify_graph_gml

            state.print(stringify_graph_gml(view_graph))

        if not node_attr:
            node_attr = True

        if not edge_attr:
            edge_attr = True

        plot_graph(
            state,
            view_graph,
            layout,
            node_labels=node_labels,
            node_attrs=node_attr,
            edge_attrs=edge_attr,
            graphviz=graphviz,
        )


@kat_script.command()
@verbose_option
@quiet_option
@debug_option
@click.pass_context
def shell(ctx):
    """Start an interactive Finesse shell."""
    from ..script.shell import KatShell

    repl = KatShell()
    repl.cmdloop()


if __name__ == "__main__":
    kat_script()
