from tabulate import tabulate

from click import echo
import numpy as np

class Table:
    def __init__(
        self,
        tabular_data,
        headers = (),
        tablefmt = "simple",
        floatfmt = "g",
        numalign = "default",
        stralign = "default",
        missingval = "",
        showindex = "default",
        disable_numparse = False,
        colalign = None,
        color = None
    ):
        self._tabular_data = tabular_data
        self._headers = headers
        self._tablefmt = tablefmt
        self._floatfmt = floatfmt
        self._numalign = numalign
        self._stralign = stralign
        self._missingval = missingval
        self._showindex = showindex
        self._disable_numparse = disable_numparse
        self._colalign = colalign
        
        if callable(color):
            self._color = color(self._tabular_data)
        else:
            self._color = color
        
        # to cache the tables once created
        self._str = None
        self._repr = None
        self._html = None
        
    
    def __str__(self):
        if self._str is None:
            self._str = tabulate(
                self._tabular_data,
                self._headers,
                self._tablefmt,
                self._floatfmt,
                self._numalign,
                self._stralign,
                self._missingval,
                self._showindex,
                self._disable_numparse,
                self._colalign)
        return self._str
    
    def __repr__(self):
        if self._repr is None:
            self._repr = tabulate(
                self._tabular_data,
                self._headers,
                self._tablefmt,
                self._floatfmt,
                self._numalign,
                self._stralign,
                self._missingval,
                self._showindex,
                self._disable_numparse,
                self._colalign)
        return self._repr
    
    def _repr_html_(self):
        if self._html is None:
            self._html = str(tabulate(
                self._tabular_data,
                self._headers,
                "html",
                self._floatfmt,
                self._numalign,
                self._stralign,
                self._missingval,
                self._showindex,
                self._disable_numparse,
                self._colalign))
        return self._html
    
    def _ipython_display_(self):
        self.print()
    
    def print(self):
        try:
            from IPython.display import display
            display(self)
        except ImportError:
            echo(str(self))
