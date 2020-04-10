import copy
from finesse.model import Model
import logging
import finesse.analysis.actions as ac
from finesse.solutions import BaseSolution
from finesse.analysis.actions import Parallel

LOGGER = logging.getLogger(__name__)


class Kat(object):
    def __init__(self, model=None, analysis=None):
        self.__model = model or Model()
        self.analysis = analysis

    @property
    def model(self):
        return self.__model

    def run(self, **kwargs):
        s = self.analysis.run(self.model)

        # Return first actual solution for something rather than base
        # unless there's multiple children
        while type(s) is BaseSolution and len(s.children) == 1:
            _s = s.children[0]
            _s.parent = None
            s.children.clear()
            s = _s

        return s

    def __parse(self, commands, finesse2=False):
        from finesse.parse import get_parser

        try:
            k = get_parser(finesse2)
            k.parse(text=commands)
            newkat = k.build(self.model)
        except Exception as e:
            exception = False
            try:
                k = get_parser(not finesse2)
                k.parse(text=commands)
                newkat = k.build()
            except Exception:
                exception = True
            else:
                if finesse2:
                    LOGGER.error(
                        "Failed to parse commands as Finesse 2 script "
                        "(This appears to be a Finesse 3 file)."
                    )
                else:
                    LOGGER.error(
                        "Failed to parse commands as Finesse 3 script "
                        "(This appears to be a Finesse 2 file). Try again with "
                        "'parse_legacy' or 'parse_legacy_file'."
                    )
                return
            if exception:
                raise e

        if self.model is None:
            self.__model = newkat.model

        self.analysis = newkat.analysis

        if not self.analysis:
            self.analysis = ac.noxaxis()

    def parse(self, commands):
        """
        Parses a mutliline string of Finesse commands and adds them to this
        `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat commands to parse.
        """
        self.__parse(commands)

    def parse_file(self, filename):
        """
        Parses a file containing Finesse commands and adds them to this
        `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat file to parse.
        """
        with open(filename) as file:
            self.__parse(file.read())

    def parse_legacy(self, commands):
        """
        Parses a mutliline string of legacy Finesse version 2 commands
        and adds them to this `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat commands to parse.
        """
        self.__parse(commands, finesse2=True)

    def parse_legacy_file(self, filename):
        """
        Parses a file containing legacy Finesse version 2 commands and
        adds them to this `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat file to parse.
        """
        with open(filename) as file:
            self.__parse(file.read(), finesse2=True)

    def deepcopy(self):
        return copy.deepcopy(self)
