"""Defines classes for displaying tables.

This code is inspired by the tabulate package which can be found at
https://github.com/astanin/python-tabulate/ and on PyPI
"""

from click import echo

# import numbers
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
        headerrow=True,
        headercolumn=True,
        color=None,
        backgroundcolor=None,
    ):
        self.table = np.array(table, dtype=object)
        self.headerrow = headerrow
        self.headercolumn = headercolumn
        self.color = color
        self.backgroundcolor = backgroundcolor

    # grid = {
    # "row_start": "|",
    # "row_end": "+\n",
    # "column_seperator": "|",
    # "row_seperator_start": "+",
    # "row_seperator": "-",
    # "row_seperator_end": "+\n",
    # "intersection": "+",
    # "table_start": "",
    # "table_end": "",
    # "color": "\033[38;2;{};{};{}m{}\033[0m",
    # "backgroundcolor": "\033[48;2;{};{};{}m{}\033[0m",
    # }

    # html = {
    # "row_start": "<tr><td>",
    # "row_end": "</td></tr>\n",
    # "column_seperator": "</td><td>",
    # "row_seperator_start": "",
    # "row_seperator": "",
    # "row_seperator_end": "",
    # "intersection": "",
    # "table_start": "<table>\n<tbody>\n",
    # "table_end": "</tbody>\n</table>",
    # "color": '<p style="color:#{:02x}{:02x}{:02x}">{}</p>',
    # "backgroundcolor": '<p style="background-color:#{:02x}{:02x}{:02x}">{}</p>',
    # }

    def get_max_column_width(self, j):
        """Determine the maximum width of an entry in this column."""
        width = 0
        for text in self.table[:, j]:
            width = max(width, len(text))
        return width

    def apply_ansi_colors(self, text, color, backgroundcolor):
        """Add the color codes to the string if necessary."""
        if not np.any(color < 0):
            text = "\033[38;2;{};{};{}m{t}\033[0m".format(*color, t=text)
        if not np.any(backgroundcolor < 0):
            text = "\033[48;2;{};{};{}m{}\033[0m".format(*backgroundcolor, text)
        return text

    def expand_string(self, text, width, align="right"):
        """Expand a string to have a certain length.

        Add `width`-len(`text`) blank spaces to the string, counting invisible
        characters in the length. `align` controls whether the spaces are added
        in front, at the end or both.

        Parameters
        ----------
        text : str
        width : int
        align : str, optional
            Must be one of "right", "left" or "center". Defaults to "right".

        Raises
        ------
        ValueError
            If the string is shorter than the given length or `align` is not
            one of the given options.
        """
        diff = width - len(text)
        if diff < 0:
            raise ValueError(
                "cannot expand text of length {:} to {:}.".format(len(text), width)
            )
        if align == "right":
            return (diff * " ") + text
        if align == "left":
            return text + (diff * " ")
        if align == "center":
            return (np.floor(diff) * " ") + text + (np.ceil(diff) * " ")
        raise ValueError(
            "invalid alignment: must be 'right', 'left' or 'center', not '"
            + repr(align)
            + "'"
        )

    def generate_row(self, i, start, headerdivision, division, end):
        """Create the `i`th row with the given elements."""
        row = start
        if self.table.shape[1] > 1:
            width = self.get_max_column_width(0)
            row += self.apply_ansi_colors(
                self.expand_string(self.table[i, 0], width),
                self.color[i, 0],
                self.backgroundcolor[i, 0],
            )
            if self.headercolumn:
                row += headerdivision
            else:
                row += division
        for j in range(1, self.table.shape[1] - 1):
            width = self.get_max_column_width(j)
            row += self.apply_ansi_colors(
                self.expand_string(self.table[i, j], width),
                self.color[i, j],
                self.backgroundcolor[i, j],
            )
            row += division
        width = self.get_max_column_width(-1)
        row += self.apply_ansi_colors(
            self.expand_string(self.table[i, -1], width),
            self.color[i, -1],
            self.backgroundcolor[i, -1],
        )
        row += end
        return row

    def generate_seperating_row(
        self, start, line, intersection, headerintersection, end
    ):
        """Generate the string seperating two rows."""
        row = start
        if self.table.shape[1] > 1:
            width = self.get_max_column_width(0)
            row += width * line
            if self.headercolumn:
                row += headerintersection
            else:
                row += intersection
        for j in range(1, self.table.shape[1] - 1):
            width = self.get_max_column_width(j)
            row += width * line
            row += intersection
        width = self.get_max_column_width(-1)
        row += width * line
        row += end
        return row

    def generate_grid_table(self):
        """Create the whole table."""
        table = ""
        if not self.headerrow:
            if self.headercolumn:
                table += self.generate_seperating_row(
                    "", "\u2500", "\u252C", "\u2565", "\u2510\n"
                )
            else:
                table += self.generate_seperating_row(
                    "\u250C", "\u2500", "\u252C", "\u253C", "\u2510\n"
                )
        if self.table.shape[0] > 1:
            if self.headercolumn:
                table += self.generate_row(0, "", "\u2551", "\u2502", "\u2502\n")
            else:
                table += self.generate_row(0, "\u2502", "\u2551", "\u2502", "\u2502\n")
            if self.headerrow:
                if self.headercolumn:
                    table += self.generate_seperating_row(
                        "", "\u2550", "\u256A", "\u256C", "\u2561\n"
                    )
                else:
                    table += self.generate_seperating_row(
                        "\u255E", "\u2550", "\u256A", "\u256C", "\u2561\n"
                    )
            else:
                if self.headercolumn:
                    table += self.generate_seperating_row(
                        "", "\u2500", "\u253C", "\u256B", "\u2524\n"
                    )
                else:
                    table += self.generate_seperating_row(
                        "\u251C", "\u2500", "\u253C", "\u256C", "\u2524\n"
                    )
        for i in range(1, self.table.shape[0] - 1):
            if self.headercolumn:
                table += self.generate_row(i, "", "\u2551", "\u2502", "\u2502\n")
                table += self.generate_seperating_row(
                    "", "\u2500", "\u253C", "\u256B", "\u2524\n"
                )
            else:
                table += self.generate_row(i, "\u2502", "\u2551", "\u2502", "\u2502\n")
                table += self.generate_seperating_row(
                    "\u251C", "\u2500", "\u253C", "\u256B", "\u2524\n"
                )
        if self.headercolumn:
            table += self.generate_row(-1, "", "\u2551", "\u2502", "\u2502\n")
            table += self.generate_seperating_row(
                "", "\u2500", "\u2534", "\u2568", "\u2518\n"
            )
        else:
            table += self.generate_row(-1, "\u2502", "\u2551", "\u2502", "\u2502\n")
            table += self.generate_seperating_row(
                "\u2514", "\u2500", "\u2534", "\u2568", "\u2518\n"
            )
        return table

    def __str__(self):
        return self.generate_grid_table()

    def generate_html_cell(self, row, column, style=dict()):
        style = style.copy()
        if (self.headerrow and row == 0) or (self.headercolumn and column == 0):
            c = '<th style="{}">{}</th>'
        else:
            c = '<td style="{}">{}</td>'

        if not np.any(self.color[row, column] < 0):
            style["color"] = "#{:02x}{:02x}{:02x}".format(*self.color[row, column])
        if not np.any(self.backgroundcolor[row, column] < 0):
            style["background-color"] = "#{:02x}{:02x}{:02x}".format(
                *self.backgroundcolor[row, column]
            )
        style_str = ""
        for key in style.keys():
            style_str += key + ":" + style[key] + ";"
        return c.format(style_str, self.table[row, column])

    def generate_html_table(self):
        table = "<table><tbody>\n"
        for i in range(self.table.shape[0]):
            table += "<tr>"
            for j in range(self.table.shape[1]):
                table += self.generate_html_cell(i, j)
            table += "</tr>\n"
        table += "</tbody></table>"
        return table

    def _repr_html_(self):
        return self.generate_html_table()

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
        shape `table.shape + (4,)` and type float with color values ranging from
        0 to 1. The returned array will be interpreted as RGBA color data, but
        the the A value will be ignored. If any value in a RGB triple is negative,
        no color will be applied to the corresponding cell.
        Accepts `matplotlib` colormaps.
    backgroundcolorfunc : func, optional
        A function to set the backgroundcolors of the cells, works like
        `colorfunc`.
    norm : func, optional
        This function is applied to the table data before passing it to the
        color functions. This is intended for normalization functions from
        `matplotlib.colors` when using `matplotlib` colormaps, but can be useful
        with other functions like `numpy.gradient`.
    number_format : str or func, optional
        Either a function to format numbers or a formatting string. The
        function must return a string.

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
        norm=None,
        number_format=None,
    ):
        table = np.array(table)

        if number_format is None:
            self.number_format = str
        elif isinstance(number_format, str):
            self.number_format = lambda x: np.array(
                [
                    [number_format.format(x[i, j]) for i in range(x.shape[0])]
                    for j in range(x.shape[1])
                ]
            )
        else:
            self.number_format = number_format

        if colnames:
            self.headerrow = True
        else:
            self.headerrow = False
        if rownames:
            self.headercolumn = True
        else:
            self.headercolumn = False

        self.table = np.full(
            (table.shape[0] + self.headerrow, table.shape[1] + self.headercolumn),
            "",
            dtype=object,
        )
        for i in range(table.shape[0]):
            for j in range(table.shape[1]):
                self.table[
                    i + self.headerrow, j + self.headercolumn
                ] = self.make_string(table[i, j], i, j)
        if colnames:
            for j in range(len(colnames)):
                self.table[0, j + self.headercolumn] = self.make_string(
                    colnames[j], -1, j
                )
        if rownames:
            for i in range(len(rownames)):
                self.table[i + self.headerrow, 0] = self.make_string(rownames[i], i, -1)

        self.make_colors(table, colorfunc, backgroundcolorfunc, norm)

    def make_colors(self, table, colorfunc, backgroundcolorfunc, norm):
        if norm is None:
            norm = lambda x: x
        self.color = np.full(self.table.shape + (4,), -1, dtype=int)
        if colorfunc is not None:
            self.color[self.headerrow :, self.headercolumn :] = np.round(
                255 * colorfunc(norm(table), 0)
            )
        self.backgroundcolor = np.full(self.table.shape + (4,), -1, dtype=int)
        if backgroundcolorfunc is not None:
            self.backgroundcolor[self.headerrow :, self.headercolumn :] = np.round(
                255 * backgroundcolorfunc(norm(table))
            )

    def make_string(self, obj, row, col):
        if (self.headerrow and row) == 0 or (self.headercolumn and col == 0):
            return str(obj)
        return self.number_format(obj)
