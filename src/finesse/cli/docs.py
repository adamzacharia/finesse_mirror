import click
from .util import KatState


@click.command()
@click.argument("query", required=False, nargs=-1)
@click.option(
    "--elements/--no-elements",
    is_flag=True,
    default=True,
    show_default=True,
    help="Show elements.",
)
@click.option(
    "--commands/--no-commands",
    is_flag=True,
    default=True,
    show_default=True,
    help="Show commands.",
)
@click.option(
    "--analyses/--no-analyses",
    is_flag=True,
    default=True,
    show_default=True,
    help="Show analyses.",
)
@click.option(
    "--keyword/--positional",
    "keyword_arguments",
    is_flag=True,
    default=True,
    show_default=True,
    help="Show keyword arguments where supported.",
)
@click.option(
    "--exact",
    is_flag=True,
    default=False,
    show_default=True,
    help=(
        "Interpret wildcard characters literally, and do not add an implicit '*' "
        "wildcard to the end of each QUERY term."
    ),
)
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    default=False,
    show_default=True,
    help="Show extended documentation for each directive.",
)
@click.pass_context
def syntax(ctx, query, elements, commands, analyses, keyword_arguments, exact, verbose):
    """Query the KatScript syntax documentation.

    \b
    Simple wildcards are supported (as long as --exact is not specified):
      - ``*`` matches 0 or more characters
      - ``?`` matches any single character
      - ``[abc]`` matches any characters in abc
      - ``[!abc]`` matches any characters not in abc

    A ``*`` is added to the end of each query term if no wildcards are present and
    --exact is not specified.

    Specify zero or more QUERY terms. By default, all syntax is shown.
    """
    from ..script import syntax

    state = ctx.ensure_object(KatState)

    for q in query:
        state.print(
            syntax(
                q, None, verbose, elements, commands, analyses, keyword_arguments, exact
            )
        )
        state.print("")


if __name__ == "__main__":
    syntax()
