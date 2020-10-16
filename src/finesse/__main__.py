"""Finesse command line interface"""

import sys
import logging
import datetime
import textwrap

import click
from click_default_group import (
    DefaultGroup,
)  # https://github.com/pallets/click/issues/430

from . import __version__, PROGRAM, DESCRIPTION


class ClickLogColorFormatter(logging.Formatter):
    """Stdout log formatter with colors."""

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

    def emit(self, record):
        try:
            msg = self.format(record)
            click.echo(msg, err=self._USE_STDERR)
        except Exception:
            self.handleError(record)


class KatState:
    """Shared state for all CLI subcommands.

    This object gets built by Click when the CLI is called and encapsulates global settings for
    use by individual commands/groups.
    """

    VERBOSITY_DEFAULT = logging.WARNING

    def __init__(self):
        # Set up the Finesse logger.
        self.logger = logging.getLogger(PROGRAM)
        handler = ClickLogHandler()
        handler.setFormatter(ClickLogColorFormatter())
        self.logger.addHandler(handler)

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

    def print(
        self, text, indent=0, error=False, exit_=False, exit_code=False, **kwargs
    ):
        text = str(text)

        if indent > 0:
            text = textwrap.indent(text, " " * 4)

        click.secho(text, err=error, **kwargs)

        if exit_:
            sys.exit(exit_code)

    def print_error(self, title, traceback=None, exit_=True, exit_code=1, **kwargs):
        if traceback is not None:
            self.print(title, error=True, fg="red", bold=True)
            self.print(
                traceback,
                indent=1,
                error=True,
                fg="red",
                exit_=True,
                exit_code=1,
                **kwargs,
            )
        else:
            self.print(title, error=True, fg="red", exit_=True, exit_code=1, **kwargs)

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


def print_banner(ctx, option, value):
    """Print the Finesse banner then exit."""
    if not value:
        return

    state = ctx.ensure_object(KatState)
    state.print_banner(exit_=True)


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


@click.group(cls=DefaultGroup, default="run", default_if_no_args=True, help=DESCRIPTION)
@click.option(
    "--banner",
    is_flag=True,
    default=False,
    callback=print_banner,
    expose_value=False,
    is_eager=True,
    help="Print the Finesse banner and exit.",
)
@click.version_option(version=__version__, prog_name=PROGRAM)
@click.pass_context
def cli(ctx):
    pass


@cli.command()
@click.argument("file", type=click.File("r"))
@click.option(
    "--plot/--no-plot",
    default=True,
    show_default=True,
    help="Display results as figure.",
)
@click.option(
    "--trace/--no-trace",
    default=False,
    show_default=True,
    help="Displays the results of a beam trace of the model.",
)
@click.option(
    "--legacy",
    is_flag=True,
    default=False,
    help="Parse kat files using the legacy Finesse 2 syntax.",
)
@verbose_option
@quiet_option
@click.pass_context
def run(
    ctx, file, plot, trace, legacy,
):
    """Run a Finesse script."""
    state = ctx.ensure_object(KatState)
    state.print_banner(file)

    from finesse import init_plotting
    from finesse.script import parse_file, parse_legacy_file

    try:
        if legacy:
            model = parse_legacy_file(file.name)
        else:
            model = parse_file(file.name)
    except Exception as error:
        state.print_error(f"PARSING ERROR:", error)

    try:
        solution = model.run()
    except Exception as error:
        state.print_error("ANALYSIS ERROR:", error)

    if trace:
        try:
            trace_solution = model.beam_trace()
        except Exception as error:
            state.print_error("TRACE ERROR:", error)

        state.print("Trace:", fg="green", bold=True)
        state.print(trace_solution)

    if solution is not None:
        state.print("Solution:", fg="green", bold=True)
        state.print(solution, indent=1)

        if plot:
            init_plotting()
            solution.plot(show=plot)


@cli.command()
@click.argument("file", type=click.File("r"))
@click.option(
    "--direction",
    type=click.Choice(("x", "y")),
    help="Direction to compute mismatches in. If not specified, both 'x' and 'y' are computed.",
)
@click.option(
    "--legacy",
    is_flag=True,
    default=False,
    help="Parse kat files using the legacy Finesse 2 syntax.",
)
@verbose_option
@quiet_option
@click.pass_context
def mismatches(ctx, file, direction, legacy):
    """Mismatch tools."""
    state = ctx.ensure_object(KatState)
    state.print_banner(file)

    from finesse.script import parse_file, parse_legacy_file

    try:
        if legacy:
            model = parse_legacy_file(file.name)
        else:
            model = parse_file(file.name)
    except Exception as error:
        state.print_error(f"PARSING ERROR:", error)

    try:
        model.print_cavity_mismatches(direction=direction)
    except Exception as error:
        state.print_error("TRACE ERROR:", error)


@cli.command()
@click.argument("file", type=click.File("r"))
@click.option(
    "--from", "from_", help="Start node.",
)
@click.option(
    "--to", help="Stop node.",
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
@click.option(
    "--legacy",
    is_flag=True,
    default=False,
    help="Parse kat files using the legacy Finesse 2 syntax.",
)
@verbose_option
@quiet_option
@click.pass_context
def trace(ctx, file, from_, to, plot, save_figure, legacy):
    """Tracing tools."""
    state = ctx.ensure_object(KatState)
    state.print_banner(file)

    from finesse import init_plotting
    from finesse.script import parse_file, parse_legacy_file

    try:
        if legacy:
            model = parse_legacy_file(file.name)
        else:
            model = parse_file(file.name)
    except Exception as error:
        state.print_error(f"PARSING ERROR:", error)

    try:
        trace_solution = model.propagate_beam(from_, to)
    except Exception as error:
        state.print_error("TRACE ERROR:", error)

    state.print("Trace:", fg="green", bold=True)
    state.print(trace_solution)

    if plot or save_figure:
        init_plotting()

        filename = save_figure.name if save_figure is not None else None
        trace_solution.plot(show=plot, filename=filename)


@cli.command()
@click.argument("file", type=click.File("r"))
@verbose_option
@quiet_option
@click.pass_context
def normalize(ctx, file):
    """Normalize kat script."""
    # Get state object to set verbosity, etc.
    state = ctx.ensure_object(KatState)

    from finesse.script import parse_file

    try:
        model = parse_file(file.name)
    except Exception as error:
        state.print_error(f"PARSING ERROR:", error)

    state.print("Normalized kat script:", fg="green", bold=True)
    state.print(model.unparse())


@cli.command()
@verbose_option
@quiet_option
@click.pass_context
def shell(ctx):
    """Start an interactive Finesse shell."""
    from finesse.script.shell import KatShell

    repl = KatShell()
    repl.cmdloop()
