"""Defines a wrapper class for the tabulate package to display colored tables."""
from tabulate import (tabulate, _normalize_tabular_data,
                      _column_type, _expand_numparse, izip_longest)

from click import echo
import numpy as np

class Table:
    """A table that can be pretty printed for terminals or displayed as html.
    
    This is a wrapper for `tabulate.tabulate` that adds the option of coloring
    the values displayed. For detailed help run
    >>> from tabulate import tabulate
    >>> help(tabulate)
    
    Additional Parameters
    ---------------------
    color : func, optional
        A function to assign colors to all numbers displayed.
        It will get called with an array `a` with all values to be displayed
        and must return an array with shape `a.shape + (3,)` and type int.
        The returned array will be interpreted as RGB color data.
    """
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
        self._headers = headers
        self._tablefmt = tablefmt
        self._floatfmt = floatfmt
        self._numalign = numalign
        self._stralign = stralign
        self._missingval = missingval
        self._disable_numparse = disable_numparse
        self._colalign = colalign
        
        self._list_of_lists, self._headers = _normalize_tabular_data(
            tabular_data, headers, showindex=showindex)
        self._list_of_lists = np.array(self._list_of_lists, dtype=object)
        a = np.array(self._list_of_lists,dtype=object)
        
        if color is None:
            self._color = None
        else:
            cols = self._list_of_lists.transpose()
            numparses = _expand_numparse(disable_numparse, len(cols))
            self._coltypes_isnumber = np.array([
                (_column_type(col, numparse=np) in (int, float)) \
                    for col, np in zip(cols, numparses)
                ], dtype=bool)
            self._color = np.zeros(self._list_of_lists.shape + (3,), dtype=int)
            self._color[:,self._coltypes_isnumber] = color(
                self._list_of_lists[:,self._coltypes_isnumber])
        
        # to cache the tables once created
        self._str = None
        self._repr = None
        self._html = None
        
        self._ansicolor = "\033[38;2;{};{};{}m{}\033[0m"
        self._htmlcolor = "<p style=\"color:#{:02x}{:02x}{:02x}\">{}</p>"
    
    def _colored_table(self, color):
        if self._color is None:
            return self._list_of_lists
        else:
            new_list = []
            for i in range(len(self._list_of_lists)):
                new_list.append([])
                for j in range(len(self._list_of_lists[i])):
                    new_list[i].append(
                        color.format(
                            *self._color[i][j], self._list_of_lists[i][j]))
            return new_list
        
    
    def __str__(self):
        if self._str is None:
            self._str = tabulate(
                self._colored_table(self._ansicolor),
                self._headers,
                self._tablefmt,
                self._floatfmt,
                self._numalign,
                self._stralign,
                self._missingval,
                self._disable_numparse,
                self._colalign)
        return self._str
    
    def __repr__(self):
        if self._repr is None:
            self._repr = tabulate(
                self._list_of_lists,
                self._headers,
                self._tablefmt,
                self._floatfmt,
                self._numalign,
                self._stralign,
                self._missingval,
                self._disable_numparse,
                self._colalign)
        return self._repr
    
    def _repr_html_(self):
        if self._html is None:
            self._html = str(tabulate(
                self._colored_table(self._htmlcolor),
                self._headers,
                "unsafehtml",
                self._floatfmt,
                self._numalign,
                self._stralign,
                self._missingval,
                self._disable_numparse,
                self._colalign))
        return self._html
    
    #def _ipython_display_(self):
        #self.print()
    
    def print(self):
        """Show the table.
        
        Will use html rendering if possible, otherwise pretty prints the table.
        """
        try:
            from IPython.display import display
            display(self)
        except ImportError:
            echo(str(self))
