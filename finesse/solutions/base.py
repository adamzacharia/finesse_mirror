"""Base solution interface.

Solution classes contain the output from a Finesse simulation, and convenience methods for
accessing, plotting and serialising that output.

Solutions intentionally do not contain references to the model that produced its results. This is so
that the solution can be serialised without requiring the model that produced it itself be
serialisable.
"""
from collections import Iterable
from functools import reduce


class TreeNode(object):
    def __init__(self, name, parent=None, empty=True):
        self.__name = name
        self.children = []
        self.parent = parent
        self.empty = empty

    def add(self, child):
        self.children.append(child)
        child.parent = self

    def get_all_children(self):
        rtn = [*self.children]
        for child in self.children:
            rtn.extend(child.get_all_children())
        return rtn

    def get_all_parents(self):
        rtn = []
        curr = self

        while curr.parent is not None:
            rtn.append(curr.parent)
            curr = curr.parent

        return rtn

    @property
    def name(self):
        return self.__name

    def get_path(self):
        children = self.get_all_children()
        return reduce(
            lambda a, b: (b.name if b.name is not None else "") + "/" + a,
            self.get_all_parents(),
            self.name,
        )

    def get(self, ipath):
        els = ipath.strip("/").split("/")
        curr = self

        for i, el in enumerate(els):
            names = tuple(child.name for child in curr.children)
            try:
                idx = names.index(el)
            except ValueError:
                idx = -1

            if idx > -1:
                curr = curr.children[idx]
            else:
                raise Exception(f"Could not find '{'/'.join(els[:(i+1)])}'")

        return curr

    def ls(self, ipath="/"):
        me = self.get_path()
        if me is None:
            me = ""
        me = me.strip("/")

        if ipath == "/":
            print(list(c.get_path()[(len(me) + 1) :] for c in self.children))
        else:
            print(list(c.get_path()[(len(me) + 1) :] for c in self.get(ipath).children))

    def draw_tree(self, fn_name=None, show_max_children=3):
        """Draws the solution tree in text form.

        Based on https://stackoverflow.com/a/49638425/2251982.

        Parameters
        ----------
        show_max_children : int, optional
            Maximum number of children to show in the tree

        Returns
        -------
        str
            The tree in textual form.
        """
        branch = "├─"
        pipe = "│"
        end = "╰─"
        dash = "─"
        first = fn_name(self) if self.name is not None else None
        char_empty = lambda x: "○" if x.empty else "●"

        lines = [char_empty(self) + " " + (first or "/")]

        fn_name = fn_name or (lambda x: x.name)

        def fill_tree(this, lpad):
            maxed_out = False
            for i, child in enumerate(this.children):
                if i >= show_max_children and i < (
                    len(this.children) - show_max_children
                ):
                    if not maxed_out:
                        lines.append(lpad + "·")
                        lines.append(lpad + "·")
                        maxed_out = True
                    continue

                if i == len(this.children) - 1:
                    s = end + dash
                    pad = "   "
                else:
                    s = branch + dash
                    pad = pipe + "  "

                lines.append(lpad + s + char_empty(child) + " " + fn_name(child))
                fill_tree(child, lpad + pad)

        fill_tree(self, "")

        return "\n".join(lines)

    def __str__(self):
        return self.draw_tree()


class SolutionTreeNode(TreeNode):
    def __init__(self, name, parent=None):
        super().__init__(name, parent)
        self.parameters_changing = []

    def get_all_parameters_changing(self):
        return reduce(
            lambda a, b: (*a, *b.parameters_changing),
            self.get_all_children(),
            (*self.parameters_changing,),
        )

    def __str__(self):
        def fn_name(child):
            if type(child) is not BaseSolution:
                r = f" - {child.__class__.__name__}"
            else:
                r = ""
            return child.name + r

        return self.draw_tree(fn_name)


class BaseSolution(SolutionTreeNode):
    def __init__(self, name, parent=None):
        super().__init__(name, parent)
        if parent is not None:
            parent.children.append(self)

    def __repr__(self):
        return f"<{self.__class__.__name__} of {self.get_path()} @ {hex(id(self))} children={len(self.children)}>"
