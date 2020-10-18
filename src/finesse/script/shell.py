"""Kat shell tools."""

import cmd

from .spec import KatSpec
from . import KatParser
from ..exceptions import FinesseException
from .. import PROGRAM, __version__, Model


class KatShell(cmd.Cmd):
    """Kat shell."""

    intro = f"Welcome to the {PROGRAM} {__version__} shell. Type help or ? to list commands.\n"
    prompt = "(kat) "
    doc_leader = "For further help on a topic, type 'help <topic>'.\n"
    doc_header = "Kat script commands:"
    misc_header = "Special commands ('!<command>'):"
    model = None
    parser = None
    solution = None

    def __init__(self, *args, **kwargs):
        # Set kat script directives as commands.
        for directive in KatSpec().directives:
            setattr(
                self.__class__, f"do_{directive}", self._wrap_kat_directive(directive)
            )
            setattr(self.__class__, f"help_{directive}", self._wrap_kat_help(directive))

        # Set help for magic methods.
        for attr in dir(self):
            if attr.startswith("_magic_"):
                setattr(self.__class__, f"help_{attr[7:]}", self._wrap_magic_help(attr))

        super().__init__(*args, **kwargs)

    @classmethod
    def _wrap_kat_directive(cls, directive):
        def wrapper(*args):
            # Get rid of self, and add the directive instead.
            shell = args[0]
            args = [directive] + list(args[1:])

            original_line = " ".join(args)

            try:
                shell.parser.parse(original_line, model=shell.model)
            except FinesseException as e:
                print(e, file=shell.stdout)

        return wrapper

    @classmethod
    def _wrap_kat_help(cls, directive):
        def wrapper(*args):
            shell = args[0]
            print(
                KatSpec().directives[directive].docstring_type.__doc__,
                file=shell.stdout,
            )

        return wrapper

    @classmethod
    def _wrap_magic_help(cls, method):
        def wrapper(*args):
            shell = args[0]
            print(
                getattr(cls, method).__doc__, file=shell.stdout,
            )

        return wrapper

    def _reset(self):
        self.model = Model()
        self.parser = KatParser()

    def preloop(self):
        self._reset()

    def close(self):
        self.model = None
        self.parser = None
        self.solution = None

    def do_shell(self, arg):
        """Handler for commands starting with "!"."""
        cmd, arg, line = self.parseline(arg)

        try:
            func = getattr(self, f"_magic_{cmd}")
        except AttributeError:
            print(f"*** Unknown syntax: !{line}", file=self.stdout)
        else:
            func(arg)

    def _magic_info(self, arg):
        """Show information about the current model (if no argument is specified) or a particular \
        model element (if its name is specified as an argument)."""
        item = self.model.reduce_get_attr(arg) if arg else self.model
        print(f"{item.info()}", file=self.stdout)

    def _magic_get(self, arg):
        """Get a model element attribute."""
        print(self.model.reduce_get_attr(arg), file=self.stdout)

    def _magic_set(self, arg):
        """Set an attribute of the model or a model element."""
        self.model.reduce_set_attr(*arg.split())

    def _magic_load(self, arg):
        """Parse the specified kat file into the current model."""
        self.model.parse_file(arg)

    def _magic_save(self, arg):
        """Save the current model to file."""
        self.model.unparse_file(arg)

    def _magic_run(self, arg):
        """Run the analysis."""
        try:
            self.solution = self.model.run()
        except FinesseException as e:
            print(e, file=self.stdout)

    def _magic_reset(self, arg):
        """Reset the model."""
        self._reset()

    def _magic_plot(self, arg):
        """Plot the solution."""
        self.solution.plot()
