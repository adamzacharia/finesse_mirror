import copy
from finesse.model import Model


class Kat(object):
    def __init__(self, model=None, analyses=None):
        self.__model = model or Model()
        self.analyses = analyses or []

    @property
    def model(self):
        return self.__model

    def run(self, **kwargs):
        if len(self.analyses) > 1:
            return {analysis: analysis.run(**kwargs) for analysis in self.analyses}

        return self.analyses[0].run(**kwargs)

    def parse(self, commands, replace_analyses=False, finesse2=False):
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

        finesse2 : :class:`bool`, optional
            If True, treat `commands` as Finesse 2 syntax. Defaults to
            false (`commands` is in Finesse 3 syntax).
        """
        from finesse.parse import get_parser
        from finesse.analysis.axes import X0Axis

        k = get_parser(finesse2)
        k.parse(text=commands)
        newkat = k.build(self.model)
        if self.model is None:
            self.__model = newkat.model
        if not replace_analyses:
            newkat.analyses.extend(self.analyses)
        self.analyses = []
        for analysis in newkat.analyses:
            if not isinstance(analysis, X0Axis):
                self.analyses.append(analysis)
        if not self.analyses:
            self.analyses.append(X0Axis(self.model))

    def parse_file(self, filename, replace_analyses=False, finesse2=False):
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

        finesse2 : :class:`bool`, optional
            If True, treat `commands` as Finesse 2 syntax. Defaults to
            false (`commands` is in Finesse 3 syntax).
        """
        with open(filename) as file:
            self.parse(file.read(), replace_analyses, finesse2)

    def deepcopy(self):
        return copy.deepcopy(self)
