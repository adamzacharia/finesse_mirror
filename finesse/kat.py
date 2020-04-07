import copy
from finesse.model import Model
import logging
import finesse.analysis.actions as ac
from finesse.solutions import BaseSolution
from finesse.analysis.actions import Parallel

LOGGER = logging.getLogger(__name__)


class Kat(object):
    def __init__(self, model=None, analyses=None):
        self.__model = model or Model()
        self.analyses = analyses or []

    @property
    def model(self):
        return self.__model

    def run(self, **kwargs):
        if len(self.analyses) > 1:
            analysis = Parallel(*self.analyses)
        else:
            analysis = self.analyses[0]

        s = analysis.run(self.model)

        # Return first actual solution for something rather than base
        # unless there's multiple children
        while type(s) is BaseSolution and len(s.children) == 1:
            _s = s.children[0]
            _s.parent = None
            s.children.clear()
            s = _s

        return s

    def __parse(self, commands, replace_analyses=False, finesse2=False):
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
            except:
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
        if not replace_analyses:
            newkat.analyses.extend(self.analyses)
        self.analyses = []

        for analysis in newkat.analyses:
            self.analyses.append(analysis)

        if not self.analyses:
            self.analyses.append(ac.noxaxis())

    def parse(self, commands, replace_analyses=False):
        """
        Parses a mutliline string of Finesse commands and adds them to this
        `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat commands to parse.

        replace_analyses : :class:`bool`, optional
            If True, replace any analysis objects this `Kat` object
            contains with those newly parsed. Defaults to false (add any
            new analyses to this object's list of analyses to run).
        """
        self.__parse(commands, replace_analyses)

    def parse_file(self, filename, replace_analyses=False):
        """
        Parses a file containing Finesse commands and adds them to this
        `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat file to parse.

        replace_analyses : :class:`bool`, optional
            If True, replace any analysis objects this `Kat` object
            contains with those newly parsed. Defaults to false (add any
            new analyses to this object's list of analyses to run).
        """
        with open(filename) as file:
            self.__parse(file.read(), replace_analyses)

    def parse_legacy(self, commands, replace_analyses=False):
        """
        Parses a mutliline string of legacy Finesse version 2 commands
        and adds them to this `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat commands to parse.

        replace_analyses : :class:`bool`, optional
            If True, replace any analysis objects this `Kat` object
            contains with those newly parsed. Defaults to false (add any
            new analyses to this object's list of analyses to run).
        """
        self.__parse(commands, replace_analyses, finesse2=True)

    def parse_legacy_file(self, filename, replace_analyses=False):
        """
        Parses a file containing legacy Finesse version 2 commands and
        adds them to this `Kat` object.

        Parameters
        ----------
        commands : :class:`str`
            The kat file to parse.

        replace_analyses : :class:`bool`, optional
            If True, replace any analysis objects this `Kat` object
            contains with those newly parsed. Defaults to false (add any
            new analyses to this object's list of analyses to run).
        """
        with open(filename) as file:
            self.__parse(file.read(), replace_analyses, finesse2=True)

    def deepcopy(self):
        return copy.deepcopy(self)
