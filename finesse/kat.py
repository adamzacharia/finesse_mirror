class Kat(object):
    def __init__(self, model, analyses):
        self.__model = model
        self.analyses = list(analyses)

    @property
    def model(self):
        return self.__model

    def run(self, **kwargs):
        if len(self.analyses) > 1:
            return {analysis: analysis.run(**kwargs) for analysis in self.analyses}

        return self.analyses[0].run(**kwargs)
