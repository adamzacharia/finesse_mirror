"""Defines classes for displaying tables.

This code is inspired by the tabulate package which can be found at
https://github.com/astanin/python-tabulate/ and on PyPI
"""

from click import echo
import numbers
import numpy as np


class BaseTable:
    """Basic class to display tables via pretty printing or html.

    This class is mainly meant to be inherited from, as it can only work with
    already formatted tables.

    Parameters
    ----------
    table : array or list
        A two dimensional array or list-of-lists containing strings.
    color : array, optional
        An array with shape `table.shape + (3,)` of type int containing RGB
        color data to control the textcolor. If any value in a RGB triple is
        negative, no color will be applied to the corresponding cell.
    backgroundcolor : array, optional
        An array to set the backgroundcolors of the cells, works like `color`.
    """

    def __init__(
        self,
        table,
        color=None,
        backgroundcolor=None,
    ):
        self.table = np.array(table, dtype=str)
        self.color = color
        self.backgroundcolor = backgroundcolor

    grid = {
        "row_start": "|",
        "row_end": "+\n",
        "column_seperator": "|",
        "row_seperator_start": "+",
        "row_seperator": "-",
        "row_seperator_end": "+\n",
        "intersection": "+",
        "table_start": "",
        "table_end": "",
        "color": "\033[38;2;{};{};{}m{}\033[0m",
        "backgroundcolor": "\033[48;2;{};{};{}m{}\033[0m",
    }

    html = {
        "row_start": "<tr><td>",
        "row_end": "</td></tr>\n",
        "column_seperator": "</td><td>",
        "row_seperator_start": "",
        "row_seperator": "",
        "row_seperator_end": "",
        "intersection": "",
        "table_start": "<table>\n<tbody>\n",
        "table_end": "</tbody>\n</table>",
        "color": '<p style="color:#{:02x}{:02x}{:02x}">{}</p>',
        "backgroundcolor": '<p style="background-color:#{:02x}{:02x}{:02x}">{}</p>',
    }

    def get_column_width(self, j):
        """Determine the maximum width of an entry in this column."""
        width = 0
        for text in self.table[:, j]:
            width = max(width, len(text))
        return width

    def apply_colors(self, text, style, color, backgroundcolor):
        """Add the color codes to the string if necessary."""
        if not np.any(color < 0):
            text = style["color"].format(*color, text)
        if not np.any(backgroundcolor < 0):
            text = style["backgroundcolor"].format(*backgroundcolor, text)
        return text

    def expand_string(self, text, width):
        """Expand `text` to length `width`

        This does not check that `width` > `len(text)` and counts invisible characters
        in the length.
        """
        return ((width - len(text)) * " ") + text

    def generate_row(self, i, style):
        """Create a row in the given style."""
        row = style["row_start"]
        for j in range(self.table.shape[1] - 1):
            width = self.get_column_width(j)
            row += self.expand_string(self.table[i, j], width)
            row += style["column_seperator"]
        width = self.get_column_width(j + 1)
        row += self.apply_colors(
            self.expand_string(self.table[i, j], width),
            style,
            self.color[i, j],
            self.backgroundcolor[i, j],
        )
        row += style["row_end"]
        return row

    def generate_seperation_row(self, style):
        """Generate the string seperating to rows."""
        row = style["row_seperator_start"]
        for j in range(self.table.shape[1] - 1):
            width = self.get_column_width(j)
            row += width * style["row_seperator"]
            row += style["intersection"]
        row += width * style["row_seperator"]
        row += style["row_seperator_end"]
        return row

    def generate_table(self, style):
        """Create the whole table."""
        table = style["table_start"]
        table += self.generate_seperation_row(style)
        for i in range(self.table.shape[0]):
            table += self.generate_row(i, style)
            table += self.generate_seperation_row(style)
        return table

    def __str__(self):
        return self.generate_table(self.grid)

    def _repr_html_(self):
        return self.generate_table(self.html)

    def print(self):
        """Show the table.

        Will use html rendering if possible, otherwise pretty prints the table.
        """
        try:
            from IPython.display import display

            display(self)
        except ImportError:
            echo(str(self))


class NumberTable(BaseTable):
    """Create a table of numbers to display via pretty printing or html.

    Parameters
    ----------
    table : array or list-of-lists
        A two dimensional object containing the values of the table.
    colnames : array or list, optional
        An array or list with the same length as the second dimension of `table`.
        These are the column names displayed in the first row.
    rownames : array or list, optional
        An array or list with the same length as the first dimension of `table`.
        These are the row names displayed in the first column.
    colorfunc : func, optional
        A function to assign colors to all values displayed. It will get
        called with `table` as argument and must return an array with
        shape `table.shape + (3,)` and type int. The returned array will be
        interpreted as RGB color data. If any value in a RGB triple is
        negative, no color will be applied to the corresponding cell.
    backgroundcolorfunc : func, optional
        A function to set the backgroundcolors of the cells, works like
        `colorfunc`.
    number_format : func, optional
        A function to format numbers. It gets applied to all numbers in `table`
        (identified as objects inheriting from `numbers.Number`) and must return
        a string.

    Notes
    -----
    To change how cells are formatted inherit from this class and overwrite
    `make_string`.
    """

    def __init__(
        self,
        table,
        colnames=None,
        rownames=None,
        colorfunc=None,
        backgroundcolorfunc=None,
        number_format=None,
    ):
        table = np.array(table, dtype=object)

        if number_format is None:
            self.number_format = str
        else:
            self.number_format = number_format

        if colnames:
            rowoffset = 1
        else:
            rowoffset = 0
        if rownames:
            coloffset = 1
        else:
            coloffset = 0

        self.table = np.full(
            (table.shape[0] + rowoffset, table.shape[1] + coloffset), "", dtype=object
        )
        for i in range(table.shape[0]):
            for j in range(table.shape[1]):
                self.table[i + rowoffset, j + coloffset] = self.make_string(
                    table[i, j], i, j
                )
        if colnames:
            for j in range(len(colnames)):
                self.table[0, j + coloffset] = self.make_string(colnames[j], -1, j)
        if rownames:
            for i in range(len(rownames)):
                self.table[i + rowoffset, 0] = self.make_string(rownames[i], i, -1)

        self.color = np.full(self.table.shape + (3,), np.nan, dtype=int)
        if colorfunc:
            self.color[rowoffset:, coloffset:] = colorfunc(table)
        self.backgroundcolor = np.full(self.table.shape + (3,), np.nan, dtype=int)
        if backgroundcolorfunc:
            self.backgroundcolor[rowoffset:, coloffset:] = backgroundcolorfunc(table)

    def make_string(self, obj, row, col):
        if isinstance(obj, str):
            return obj
        if isinstance(obj, numbers.Number):
            return self.number_format(obj)
        return str(obj)
