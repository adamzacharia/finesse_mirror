"""Finesse command line interface"""

import sys
import logging
import datetime
import textwrap
from fnmatch import fnmatch

import click
from click_default_group import (
    DefaultGroup,
)  # https://github.com/pallets/click/issues/430
import tabulate

from . import (
    __version__,
    PROGRAM,
    DESCRIPTION,
)
from .config import FinesseConfig
from .environment import show_tracebacks
from .utilities import graph_layouts, ngettext, add_linenos


class ClickLogColorFormatter(logging.Formatter):
    """Stdout log formatter with colors."""

    # Log prefix format.
    # NOTE: this is NOT a :py:class:`logging.Formatter` compatible format string, but rather a
    # format specific to this class.
    PREFIX_FORMAT = "{short_name:>25s} [{record.levelname:>8s}]:"

    STYLES = {
        "critical": {"fg": "red",},
        "error": {"fg": "red",},
        "warning": {"fg": "yellow",},
        "info": {"fg": "green",},
        "debug": {"fg": "blue",},
    }

    def format(self, record):
        if record.exc_info:
            # Skip formatting of exception info.
            return super().format(record)

        level = record.levelname.casefold()
        msg = record.getMessage()

        if level in self.STYLES:
            # Remove "finesse." prefix.
            short_name = (
                record.name[8:] if record.name.startswith("finesse.") else record.name
            )

            prefix = click.style(
                self.PREFIX_FORMAT.format(short_name=short_name, record=record),
                **self.STYLES[level],
            )
            msg = "\n".join(f"{prefix} {line}" for line in msg.splitlines())

        return msg


class ClickLogHandler(logging.Handler):
    """Log handler that prints logs in a color-supporting platform-independent way."""

    # Use stderr instead of stdout.
    _USE_STDERR = True

    def __init__(self):
        super().__init__()
        self.__excluded_channels = []

    def exclude(self, pattern):
        self.__excluded_channels.append(pattern)

    def emit(self, record):
        try:
            msg = self.format(record)
            click.echo(msg, err=self._USE_STDERR)
        except Exception:
            self.handleError(record)

    def filter(self, record):
        for pattern in self.__excluded_channels:
            if fnmatch(record.name, pattern):
                # Skip the record.
                return
        return record


class KatState:
    """Shared state for all CLI subcommands.

    This object gets built by Click when the CLI is called and encapsulates global settings for
    use by individual commands/groups.
    """

    VERBOSITY_DEFAULT = logging.WARNING

    def __init__(self):
        # Set up the Finesse logger.
        self.logger = logging.getLogger(PROGRAM)
        self.handler = ClickLogHandler()
        self.handler.setFormatter(ClickLogColorFormatter())
        self.logger.addHandler(self.handler)

        self.verbosity = self.VERBOSITY_DEFAULT

        # Log the version now that we've set everything up.
        self.logger.debug(f"{PROGRAM} {__version__}")

    @property
    def verbosity(self):
        """Log verbosity on stdout"""
        return self.logger.getEffectiveLevel()

    @verbosity.setter
    def verbosity(self, verbosity):
        verbosity = min(logging.CRITICAL, max(logging.DEBUG, verbosity))
        self.logger.setLevel(verbosity)

    @property
    def verbose(self):
        """Verbose output enabled

        Returns True if the verbosity is enough for INFO or DEBUG messages to be displayed.
        """
        return self.verbosity <= self.VERBOSITY_DEFAULT

    @property
    def debug(self):
        return show_tracebacks()

    @debug.setter
    def debug(self, value):
        show_tracebacks(value)

    def exclude(self, pattern):
        """Exclude records from loggers with names matching the specified pattern."""
        self.handler.exclude(pattern)

    def print(
        self, text=None, indent=0, error=False, exit_=False, exit_code=False, **kwargs
    ):
        if text:
            text = str(text)

            if indent > 0:
                text = textwrap.indent(text, " " * 4)

        click.secho(text, err=error, **kwargs)

        if exit_:
            sys.exit(exit_code)

    def print_error(
        self, exception_or_msg, title=None, exit_=True, exit_code=1, **kwargs
    ):
        if title:
            self.print(title, error=True, fg="red", bold=True)

        if self.debug and isinstance(exception_or_msg, BaseException):
            # Print the full traceback.
            from traceback import format_exception

            # Only print the traceback part of the exception, because the message is printed below.
            # FIXME: the `etype` is not used here, and the second parameter set to None results in
            # "NoneType: None" being printed by `TracebackException` after the traceback...
            etype, _, tb = sys.exc_info()
            trace = "".join(format_exception(etype, None, tb))
            self.print(trace, indent=1)

        try:
            error_msg = exception_or_msg.rubric()
            chunks = exception_or_msg.chunkify()
        except AttributeError:
            # Format the whole error as red.
            fg = "red"
        else:
            fg = None

            # Format the error line as red.
            msg = f"{error_msg}\n"
            errorlines = []
            linenos = []
            errorlinenos = set()
            for lineno, linechunks in chunks.items():
                line = ""
                for bounds, is_error in linechunks:
                    if is_error:
                        chunkfg = "red"
                        errorlinenos.add(lineno)
                    else:
                        chunkfg = None
                    chunktxt = exception_or_msg.container.script(bounds)
                    # Don't style empty text, so we can avoid adding empty lines.
                    if chunktxt:
                        line += click.style(chunktxt, fg=chunkfg)

                if line:
                    linenos.append(lineno)
                    errorlines.append(line)

            # Add line numbers.
            numberedlines = add_linenos(linenos, errorlines)

            # Add message for missing lines.
            finallines = []
            lastlineno = None
            for lineno, line in zip(linenos, numberedlines):
                if lastlineno:
                    diff = lineno - lastlineno
                    if diff > 1:
                        missingmsg = ngettext(
                            diff - 1, "%d missing line", "%d missing lines"
                        )
                        finallines.append(f"   *** {missingmsg} ***")
                prefix = "-->" if lineno in errorlinenos else "   "
                finallines.append(prefix + line)
                lastlineno = lineno
            exception_or_msg = msg + "\n".join(finallines)

        self.print(
            exception_or_msg,
            error=True,
            fg=fg,
            exit_=exit_,
            exit_code=exit_code,
            **kwargs,
        )

    def print_banner(self, kat_file=None, **kwargs):
        """Print Finesse banner."""
        if not self.verbose:
            return

        input_file = f"Input file: {kat_file.name}" if kat_file else ""
        timenow = datetime.datetime.now().strftime("%d %B %Y, %H:%M:%S")

        self.print(
            f"""------------------------------------------------------------------------
                     FINESSE {__version__}
        o_.-=.       Frequency domain INterferomEter Simulation SoftwarE
        (\\'\".\\|                         http://www.gwoptics.org/finesse/
        .>' (_--.
    _=/d   ,^\\       {input_file}
    ~~ \\)-'   '
    / |
    '  '                                       {timenow}
------------------------------------------------------------------------""",
            **kwargs,
        )


def set_verbosity(ctx, option, value):
    """Callback to set stdout verbosity for root CLI command."""
    if not value:
        return

    state = ctx.ensure_object(KatState)

    if option.name == "verbose":
        offset = -10 * value
    elif option.name == "quiet":
        offset = 10 * value
    else:
        raise ValueError("Unsupported option.")

    state.verbosity = state.VERBOSITY_DEFAULT + offset


def set_debug(ctx, option, value):
    if not value:
        return

    state = ctx.ensure_object(KatState)
    state.debug = value


def set_log_excludes(ctx, option, value):
    if not value:
        return

    state = ctx.ensure_object(KatState)
    for exclude in value:
        state.exclude(exclude)


def print_banner(ctx, option, value):
    """Show the Finesse banner and exit."""
    if not value:
        return

    state = ctx.ensure_object(KatState)
    state.print_banner(exit_=True)


def parse_path(state, path, legacy=False, **error_kwargs):
    from finesse.script import parse_file, parse_legacy_file

    try:
        if legacy:
            return parse_legacy_file(path)
        else:
            return parse_file(path)
    except Exception as error:
        state.print_error(error, title="PARSING ERROR:", **error_kwargs)


def plot_graph(state, network, layout, graphviz=False):
    from .plotting.graph import plot_nx_graph, plot_graphviz

    if graphviz:
        try:
            plot_graphviz(network, layout)
        except ImportError as e:
            state.print_error(e, title="Dependency not installed")
    else:
        plot_nx_graph(network, layout)


input_file_argument = click.argument("input_file", type=click.File("r"))
output_file_argument = click.argument("output_file", type=click.File("w"), default="-")
plot_option = click.option(
    "--plot/--no-plot",
    default=True,
    show_default=True,
    help="Display results as figure.",
)
trace_option = click.option(
    "--trace/--no-trace",
    default=False,
    show_default=True,
    help="Displays the results of a beam trace of the model.",
)
graphviz_option = click.option(
    "--graphviz",
    is_flag=True,
    default=False,
    show_default=True,
    help="Generate layout and display using Graphviz.",
)
graph_layout_argument = click.option(
    "--layout",
    type=click.Choice(graph_layouts().keys()),
    default="spring",
    help="Graph layout algorithm to use.",
)
network_type_argument = click.option(
    "-t",
    "--type",
    "network_type",
    type=click.Choice(("full", "components", "optical")),
    default="full",
    help="Network to plot.",
)
table_format_argument = click.option(
    "--table-format",
    type=click.Choice(tabulate.tabulate_formats),
    default="fancy_grid",
    help="Table format to use.",
)
legacy_option = click.option(
    "--legacy",
    is_flag=True,
    default=False,
    help="Specify that the input file uses Finesse 2 syntax.",
)
verbose_option = click.option(
    "-v",
    "--verbose",
    count=True,
    callback=set_verbosity,
    expose_value=False,
    is_eager=True,
    help="Increase verbosity of log output (can be specified multiple times).",
)
quiet_option = click.option(
    "-q",
    "--quiet",
    count=True,
    callback=set_verbosity,
    expose_value=False,
    is_eager=True,
    help="Decrease verbosity of log output (can be specified multiple times).",
)
debug_option = click.option(
    "--debug",
    is_flag=True,
    default=False,
    callback=set_debug,
    expose_value=False,
    is_eager=True,
    help="Enable debug mode (print tracebacks).",
)
log_exclude_option = click.option(
    "--log-exclude",
    multiple=True,
    callback=set_log_excludes,
    expose_value=False,
    is_eager=True,
    help="Ignore log records from a particular logger (wildcards allowed).",
)


@click.group(cls=DefaultGroup, default="run", help=DESCRIPTION)
@click.option(
    "--banner",
    is_flag=True,
    default=False,
    callback=print_banner,
    expose_value=False,
    is_eager=True,
    help=print_banner.__doc__,
)
@click.version_option(version=__version__, prog_name=PROGRAM)
@click.pass_context
def cli(ctx):
    pass


@cli.command()
@input_file_argument
@plot_option
@trace_option
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def run(
    ctx, input_file, plot, trace, legacy,
):
    """Run a Finesse script."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    model = parse_path(state, input_file, legacy=legacy)

    try:
        solution = model.run()
    except Exception as e:
        state.print_error(e, title="ANALYSIS ERROR:")

    if trace:
        try:
            trace_solution = model.beam_trace()
        except Exception as e:
            state.print_error(e, title="TRACE ERROR:")

        state.print("Trace:", fg="green", bold=True)
        state.print(trace_solution)

    if solution is not None:
        state.print("Solution:", fg="green", bold=True)
        state.print(solution, indent=1)

        if plot:
            from finesse import configure

            configure(plotting=True)
            solution.plot(show=plot)


@cli.command()
@click.option(
    "--paths",
    is_flag=True,
    default=True,
    show_default=True,
    help="Show the paths used to build the configuration.",
)
@click.option(
    "--dump/--no-dump",
    is_flag=True,
    default=False,
    show_default=True,
    help="Show the current configuration in a table.",
)
@table_format_argument
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def config(ctx, paths, dump, table_format):
    """Configuration information."""
    state = ctx.ensure_object(KatState)
    config = FinesseConfig()

    if paths:
        state.print(
            "Configuration paths (1 = highest priority; ✓ = found, ✗ = not found):",
            fg="green",
            bold=True,
        )

        # FIXME: Python 3.7 dicts are guaranteed ordered but don't implement __reversed__ until 3.8.
        # Remove the use of OrderedDict here once Finesse 3.8 is the minimum requirement (see #197).
        from collections import OrderedDict

        configs = OrderedDict(FinesseConfig.user_config_paths()).items()

        for priority, (_, path) in enumerate(reversed(configs), start=1):
            mark = "✓" if path.exists() else "✗"
            pathstr = click.format_filename(str(path))
            state.print(f"{mark} {priority}: {pathstr}", indent=1)

    if dump:
        rows = []
        for section in config.sections():
            _section = click.style(section, fg="green", bold=True)
            for option, value in config.items(section):
                option = click.style(option, fg="blue", bold=True)
                rows.append((_section, option, value))

        state.print(tabulate.tabulate(rows, tablefmt=table_format))


@cli.command()
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def config_edit(ctx):
    """Open the user configuration in the system default editor."""
    state = ctx.ensure_object(KatState)

    state.print("Opening user configuration in system editor...", fg="green", bold=True)
    click.edit(filename=FinesseConfig.user_config_path(), extension=".ini")


@cli.command()
@click.confirmation_option(
    prompt=(
        f"Are you sure you wish to reset the user configuration at "
        f"{FinesseConfig.user_config_path()}?"
    )
)
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def config_reset(ctx):
    """Reset the user configuration."""
    state = ctx.ensure_object(KatState)

    try:
        FinesseConfig.write_user_config(force=True)
    except Exception as e:
        state.print_error(e, title="ERROR:")

    state.print("Successfully reset user configuration.", fg="green", bold=True)


@cli.command()
@input_file_argument
@click.option(
    "--summary/--no-summary", is_flag=True, default=True, help="Show summary."
)
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def info(ctx, input_file, summary, legacy):
    """Print information about a model parsed from a script."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    model = parse_path(state, input_file, legacy=legacy)

    if summary:
        state.print("Summary:", fg="green", bold=True)
        state.print(model.info())


@cli.command()
@input_file_argument
@click.option(
    "--from", "from_", help="Start node.",
)
@click.option(
    "--to", help="Stop node.",
)
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def path(ctx, input_file, from_, to, legacy):
    """Print information about a path through the parsed model."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    model = parse_path(state, input_file, legacy=legacy)

    state.print(model.path(from_, to))


@cli.command()
@input_file_argument
@network_type_argument
@graph_layout_argument
@graphviz_option
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def graph(ctx, input_file, network_type, layout, graphviz, legacy):
    """Show the parsed model graph."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    model = parse_path(state, input_file, legacy=legacy)

    try:
        plot_graph(state, model.get_network(network_type), layout, graphviz)
    except Exception as e:
        state.print_error(e)


@cli.command()
@input_file_argument
@click.option(
    "--direction",
    type=click.Choice(("x", "y")),
    help="Direction to compute mismatches in. If not specified, both 'x' and 'y' are computed.",
)
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def mismatches(ctx, input_file, direction, legacy):
    """Mismatch tools."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    model = parse_path(state, input_file, legacy=legacy)

    try:
        model.print_cavity_mismatches(direction=direction)
    except Exception as e:
        state.print_error(e, title="TRACE ERROR:")


@cli.command()
@input_file_argument
@click.option(
    "--from", "from_", help="Start node.",
)
@click.option(
    "--to", help="Stop node.",
)
@click.option(
    "--symbolic",
    is_flag=True,
    default=False,
    show_default=True,
    help="Perform symbolic trace computation.",
)
@click.option(
    "--print-distances",
    is_flag=True,
    default=False,
    show_default=True,
    help="Print component distances matrix.",
)
@click.option(
    "--plot/--no-plot",
    default=True,
    show_default=True,
    help="Display results as figure.",
)
@click.option(
    "--save-figure",
    type=click.File("wb", lazy=False),
    help="Save image of figure to file.",
)
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def trace(
    ctx, input_file, from_, to, symbolic, print_distances, plot, save_figure, legacy
):
    """Tracing tools."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    model = parse_path(state, input_file, legacy=legacy)

    try:
        trace_solution = model.propagate_beam(from_, to, symbolic=symbolic)
    except Exception as e:
        state.print_error(e, title="TRACE ERROR:")

    state.print("Trace:", fg="green", bold=True)
    state.print(trace_solution)

    if print_distances:
        # FIXME: print using state.
        trace_solution.print_distances_matrix()

    if plot or save_figure:
        from finesse import configure

        configure(plotting=True)
        trace_solution.plot(show=plot, filename=save_figure)


@cli.command()
@input_file_argument
@click.option(
    "--from", "from_", help="Start node.",
)
@click.option(
    "--to", help="Stop node.",
)
@click.option(
    "-p",
    "--parameter",
    "params",
    type=(str, click.Choice(("lin", "log")), float, float, int),
    multiple=True,
    help=(
        "Model parameter to animate in the form '<param> lin|log <start> <stop> <step>' (can be "
        "specified multiple times)."
    ),
)
@click.option(
    "--property",
    "props",
    type=click.Choice(("beamsize", "gouy", "curvature", "all")),
    multiple=True,
    help="Property to animate (can be specified multiple times).",
)
@click.option(
    "-i",
    "--interval",
    type=float,
    default=200,
    help="Delay between frames in milliseconds.",
)
@click.option(
    "--save-figure",
    type=click.Path(dir_okay=False, writable=True),
    help="Save image of figure to file.",
)
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def trace_animation(
    ctx, input_file, from_, to, params, props, interval, save_figure, legacy
):
    """Animate a trace."""
    state = ctx.ensure_object(KatState)
    state.print_banner(input_file)

    model = parse_path(state, input_file, legacy=legacy)

    try:
        trace_solution = model.propagate_beam(from_, to, symbolic=True)
    except Exception as e:
        state.print_error(e, title="TRACE ERROR:")

    def parse_param_sweep(param, scale, start, stop, step):
        import numpy as np

        param = model.reduce_get_attr(param)
        func = np.linspace if scale == "lin" else np.logspace
        return param, func(start, stop, step)

    parameters = dict(parse_param_sweep(*param) for param in params)
    trace_solution.animate(parameters, *props, interval=interval, filename=save_figure)


@cli.command()
@input_file_argument
@output_file_argument
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def convert(ctx, input_file, output_file, legacy):
    """Convert and normalize kat script to canonical form.

    This can be used to convert Finesse 2 or Finesse 3 scripts to canonical Finesse 3 form. Note
    that some Finesse 2 instructions are not supported. The resulting script is arranged in standard
    order and with standard spacing.

    If OUTPUT_FILE is not specified, it defaults to stdout.
    """
    # Get state object to set verbosity, etc.
    state = ctx.ensure_object(KatState)

    model = parse_path(state, input_file, legacy=legacy)
    model.unparse_file(output_file)


@cli.group()
@click.pass_context
def debug(ctx):
    """Debug tools."""
    # The debug flag is implied.
    set_debug(ctx, None, True)


@debug.command(name="run")
@input_file_argument
@plot_option
@trace_option
@legacy_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def run_debug(
    ctx, input_file, plot, trace, legacy,
):
    """Run a Finesse script with Python fault handler enabled.

    If the file extension is 'py', it is interpreted as Python code; otherwise it is parsed assuming
    it to be kat script.
    """
    import os
    import faulthandler

    click.secho("Enabling Python fault handler", fg="yellow")
    faulthandler.enable()

    root, ext = os.path.splitext(input_file.name)
    if ext.casefold() == ".py":
        exec(input_file.read())
    else:
        # Forward arguments to normal "run" command.
        ctx.forward(run)


@debug.command()
@input_file_argument
@graph_layout_argument
@graphviz_option
@verbose_option
@quiet_option
@debug_option
@log_exclude_option
@click.pass_context
def ast(ctx, input_file, layout, graphviz):
    """Plot parsed syntax tree."""
    from finesse.script.builder import KatParser

    # Get state object to set verbosity, etc.
    state = ctx.ensure_object(KatState)

    script = input_file.read()
    builder = KatParser()

    try:
        parser = builder._parse(script)
    except Exception as e:
        state.print_error(e, title="PARSING ERROR:")

    try:
        plot_graph(state, parser.ast, layout, graphviz)
    except Exception as e:
        state.print_error(e)
