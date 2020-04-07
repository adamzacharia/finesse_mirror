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
    def __init__(self, name, parent=[]):
        self.__name = name
        self.children = []
        self.parent = parent
        self.parameters_changing = []

    @property
    def name(self):
        return self.__name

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

    def get_all_parameters_changing(self):
        return reduce(
            lambda a, b: (*a, *b.parameters_changing),
            self.get_all_children(),
            (*self.parameters_changing,),
        )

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


class BaseSolution(TreeNode):
    def __init__(self, name, parent):
        super().__init__(name, parent)
        if parent is not None:
            parent.children.append(self)

    def __repr__(self):
        return f"<{self.__class__.__name__} of {self.get_path()} @ {hex(id(self))} children={len(self.children)}>"
