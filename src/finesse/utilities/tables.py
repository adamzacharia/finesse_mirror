"""Defines classes for displaying tables.

This code is inspired by the tabulate package which can be found at
https://github.com/astanin/python-tabulate/ and on PyPI
"""

from click import echo
from html import escape as htmlescape
import numpy as np


class BaseTable:
    """Basic class to display tables via pretty printing or html.

    This class is mainly meant to be inherited from, as it can only work with
    already formatted tables.

    Parameters
    ----------
    table : array or list
        A two dimensional array or list-of-lists containing strings.
    headerrow : bool, default=True
        Whether the first row is a header.
    headercolumns : bool, default=True
        Whether the first column is a header.
    color : array, optional
        An array with shape `table.shape + (3,)` of type int containing RGB
        color data to control the textcolor. If any value in a RGB triple is
        negative, no color will be applied to the corresponding cell.
    backgroundcolor : array, optional
        An array to set the backgroundcolors of the cells, works like `color`.
    alignment : array, optional
        An array with on of ("left", "center", "right) for each cell.

    Notes
    -----
    Instead of arrays, color, backgroundcolor and alignment can be given only
    one option per row, column or total. This will be expanded for the whole
    table.
    """

    def __init__(
        self,
        table,
        headerrow=True,
        headercolumn=True,
        color=None,
        backgroundcolor=None,
        alignment="left",
    ):
        self.table = np.array(table, dtype=object)
        self.headerrow = headerrow
        self.headercolumn = headercolumn
        self.color = self.make_option_array(color)
        self.backgroundcolor = self.make_option_array(backgroundcolor)
        self.alignment = self.make_option_array(alignment)

    def make_option_array(self, option, dtype=object):
        isarray = False
        if isinstance(option, np.ndarray):
            a = option
            isarray = True
        else:
            try:
                a = np.array(option, dtype=dtype)
            except Exception:
                pass
            else:
                isarray = True
        if isarray:
            if a.shape[:2] == self.table.shape:
                return a
            elif a.shape[:2] == (1, self.table.shape[1]):
                # expand to all rows
                return np.array(
                    [a[0, :] for i in range(self.table.shape[0])], dtype=dtype
                )
            elif a.shape[:2] == (self.table.shape[0], 1):
                # expand to all columns
                return np.array(
                    [
                        [a[i, :]] * self.table.shape[1]
                        for i in range(self.table.shape[0])
                    ],
                    dtype=dtype,
                )
        return np.full(self.table.shape, option, dtype=dtype)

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
            return (
                (int(np.floor(diff / 2)) * " ") + text + (int(np.ceil(diff / 2)) * " ")
            )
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
                self.expand_string(self.table[i, 0], width, self.alignment[i, 0]),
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
                self.expand_string(self.table[i, j], width, self.alignment[i, j]),
                self.color[i, j],
                self.backgroundcolor[i, j],
            )
            row += division
        width = self.get_max_column_width(-1)
        row += self.apply_ansi_colors(
            self.expand_string(self.table[i, -1], width, self.alignment[i, -1]),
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
        if self.headercolumn:
            table += self.generate_seperating_row(
                "\u250C", "\u2500", "\u252C", "\u2565", "\u2510\n"
            )
        else:
            table += self.generate_seperating_row(
                "\u250C", "\u2500", "\u252C", "\u253C", "\u2510\n"
            )
        if self.table.shape[0] > 1:
            table += self.generate_row(0, "\u2502", "\u2551", "\u2502", "\u2502\n")
            if self.headerrow:
                table += self.generate_seperating_row(
                    "\u255E", "\u2550", "\u256A", "\u256C", "\u2561\n"
                )
            else:
                if self.headercolumn:
                    table += self.generate_seperating_row(
                        "\u251C", "\u2500", "\u253C", "\u256B", "\u2524\n"
                    )
                else:
                    table += self.generate_seperating_row(
                        "\u251C", "\u2500", "\u253C", "\u256C", "\u2524\n"
                    )
        for i in range(1, self.table.shape[0] - 1):
            table += self.generate_row(i, "\u2502", "\u2551", "\u2502", "\u2502\n")
            table += self.generate_seperating_row(
                "\u251C", "\u2500", "\u253C", "\u256B", "\u2524\n"
            )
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
        style["text-align"] = self.alignment[row, column]
        style_str = ""
        for key in style.keys():
            style_str += key + ":" + style[key] + ";"
        return c.format(style_str, htmlescape(self.table[row, column]))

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

    def generate_csv(self):
        csv = ""
        for i in range(self.table.shape[0]):
            for j in range(self.table.shape[1]):
                csv += self.table[i, j]
                if j + 1 < self.table.shape[1]:
                    csv += ";"
            if i + 1 < self.table.shape[0]:
                csv += "\n"
        return csv

    def escape_latex(self, text):
        latex_special = {
            "&": r"\&",
            "%": r"\%",
            "$": r"\$",
            "#": r"\#",
            "_": r"\_",
            "{": r"\{",
            "}": r"\}",
            "~": r"\textasciitilde",
            "^": r"\textasciicircum",
            "\\": r"\textbackslash",
        }
        return "".join(map(lambda c: latex_special.get(c, c), text))

    def make_latex_str(self, row, column):
        text = self.escape_latex(self.table[row, column])
        if not np.any(self.color[row, column] < 0):
            text = (
                r"\textcolor{colorredgreenblue}{TEXT}".replace(
                    "red", "{:03.0f}".format(self.color[row, column][0])
                )
                .replace("green", "{:03.0f}".format(self.color[row, column][1]))
                .replace("blue", "{:03.0f}".format(self.color[row, column][2]))
                .replace("TEXT", text)
            )
        if self.alignment[row, column] != self.alignment[0, column]:
            if self.alignment[row, column] == "left":
                align = r"\multicolumn{1}{|l|}{text}"
            elif self.alignment[row, column] == "right":
                align = r"\multicolumn{1}{|r|}{text}"
            elif self.alignment[row, column] == "center":
                align = r"\multicolumn{1}{|c|}{text}"
            text = align.replace("text", text)
        return text

    def make_latex_colors(self):
        colors = np.concatenate((self.color, self.backgroundcolor))
        colors = np.unique(colors.reshape(-1, colors.shape[-1]), axis=0)
        define = "\\definecolor{colorredgreenblue}{RGB}{red, green, blue}\n"
        text = ""
        for color in colors:
            if not np.any(color < 0):
                text += (
                    define.replace("red", "{:03.0f}".format(color[0]))
                    .replace("green", "{:03.0f}".format(color[1]))
                    .replace("blue", "{:03.0f}".format(color[2]))
                )
        return text

    def generate_latex(self):
        latex = "\\begin{table}\n"
        latex += self.make_latex_colors()
        latex += "\\begin{tabular}{"
        for j in range(self.table.shape[0]):
            latex += "|"
            if self.alignment[0, j] == "left":
                latex += "l"
            elif self.alignment[0, j] == "right":
                latex += "r"
            elif self.alignment[0, j] == "center":
                latex += "c"
        latex += "|}\n"
        for i in range(self.table.shape[0]):
            latex += "\\hline\n"
            latex += self.make_latex_str(i, 0)
            for j in range(1, self.table.shape[1]):
                latex += " & "
                latex += self.make_latex_str(i, j)
            latex += "\\\\\n"
        latex += "\\hline\n"
        latex += "\\end{tabular}\n\\end{table}"
        return latex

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
            self.number_format = lambda x: number_format.format(x)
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
                ] = self.make_string(
                    table[i, j], i + self.headerrow, j + self.headercolumn
                )
        if colnames:
            for j in range(len(colnames)):
                self.table[0, j + self.headercolumn] = self.make_string(
                    colnames[j], 0, j + self.headercolumn
                )
        if rownames:
            for i in range(len(rownames)):
                self.table[i + self.headerrow, 0] = self.make_string(
                    rownames[i], i + self.headerrow, 0
                )

        self.color, self.backgroundcolor = self.make_colors(
            table, colorfunc, backgroundcolorfunc, norm
        )

        self.alignment = np.full(
            (
                self.table.shape[0] + self.headerrow,
                self.table.shape[1] + self.headercolumn,
            ),
            "right",
            dtype=object,
        )
        if self.headerrow:
            self.alignment[0, :] = "center"
        if self.headercolumn:
            self.alignment[:, 0] = "center"

    def make_colors(self, table, colorfunc, backgroundcolorfunc, norm):
        if norm is None:
            norm = lambda x: x
        color = np.full(self.table.shape + (4,), -1, dtype=int)
        if colorfunc is not None:
            color[self.headerrow :, self.headercolumn :] = np.round(
                255 * colorfunc(norm(table)), 0
            )
        backgroundcolor = np.full(self.table.shape + (4,), -1, dtype=int)
        if backgroundcolorfunc is not None:
            backgroundcolor[self.headerrow :, self.headercolumn :] = np.round(
                255 * backgroundcolorfunc(norm(table)), 0
            )
        return color, backgroundcolor

    def make_string(self, obj, row, col):
        if (self.headerrow and row) == 0 or (self.headercolumn and col == 0):
            return str(obj)
        return self.number_format(obj)
