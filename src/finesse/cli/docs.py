import fnmatch
import click
from .util import KatState


@click.command()
@click.argument("query", required=False, nargs=-1)
@click.option(
    "--elements",
    is_flag=True,
    default=False,
    show_default=True,
    help="Show only elements.",
)
@click.option(
    "--commands",
    is_flag=True,
    default=False,
    show_default=True,
    help="Show only commands.",
)
@click.option(
    "--analyses",
    is_flag=True,
    default=False,
    show_default=True,
    help="Show only analyses.",
)
@click.pass_context
def syntax(ctx, query, elements, commands, analyses):
    """Kat script syntax documentation."""
    from ..script.spec import KatSpec
    from ..script.generator import KatSyntaxUnparser

    state = ctx.ensure_object(KatState)
    spec = KatSpec()
    syntax_unparser = KatSyntaxUnparser()

    if not elements and not commands and not analyses:
        directives = spec.directives
    else:
        directives = {}

        if elements:
            directives.update(spec.elements)
        if commands:
            directives.update(spec.commands)
        if analyses:
            directives.update(spec.analyses)

    syntaxes = []
    for directive in directives:
        if query and not any(fnmatch.fnmatch(directive, q) for q in query):
            continue

        syntaxes.append(directive)

    if not syntaxes:
        state.print_error("No directives found.")

    for directive in sorted(syntaxes):
        print(directive)
        syntax = syntax_unparser.syntax(directives[directive])
        state.print(f"{directive}: {syntax}")
