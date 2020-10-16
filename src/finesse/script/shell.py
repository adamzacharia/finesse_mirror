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
        for directive in KatSpec().directives:
            setattr(
                self.__class__, f"do_{directive}", self._wrap_kat_directive(directive)
            )
            setattr(self.__class__, f"help_{directive}", self._wrap_kat_help(directive))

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

    def preloop(self):
        self.model = Model()
        self.parser = KatParser()

    def close(self):
        self.model = None
        self.parser = None
        self.solution = None

    def do_shell(self, arg):
        """Handler for commands starting with "!"."""
        cmd, arg, line = self.parseline(arg)

        if cmd == "info":
            self._magic_info(arg)
        elif cmd == "load":
            self._magic_load(arg)
        elif cmd == "save":
            self._magic_save(arg)
        elif cmd == "run":
            self._magic_run(arg)
        elif cmd == "plot":
            self._magic_plot(arg)
        else:
            print(f"*** Unknown syntax: !{line}", file=self.stdout)

    def _magic_info(self, arg):
        """Show information about the current model (if no argument is specified) or a particular \
        model element (if its name is specified as an argument)."""
        item = getattr(self.model, arg, self.model)
        print(f"{item.info()}", file=self.stdout)

    def help_info(self):
        """Help for the '!info' command."""
        print(f"{self._magic_info.__doc__}", file=self.stdout)

    def _magic_load(self, arg):
        """Parse the specified kat file into the current model."""
        self.model.parse_file(arg)

    def help_load(self):
        """Help for the '!load' command."""
        print(f"{self._magic_load.__doc__}", file=self.stdout)

    def _magic_save(self, arg):
        """Save the current model to file."""
        self.model.unparse_file(arg)

    def help_save(self):
        """Help for the '!save' command."""
        print(f"{self._magic_save.__doc__}", file=self.stdout)

    def _magic_run(self, arg):
        """Run the analysis."""
        self.solution = self.model.run()

    def help_run(self):
        """Help for the '!run' command."""
        print(f"{self._magic_run.__doc__}", file=self.stdout)

    def _magic_plot(self, arg):
        """Plot the solution."""
        self.solution.plot()

    def help_plot(self):
        """Help for the '!plot' command."""
        print(f"{self._magic_plot.__doc__}", file=self.stdout)
