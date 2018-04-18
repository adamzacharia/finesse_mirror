import networkx as nx
import numpy as np
import scipy.sparse as sps
from pyfinesse.components import *
from pyfinesse import constants

class Matrix:
    def __init__(self, graph, freq=0):
        self.graph = graph
        self.freq = freq
        self.rebuild()

    def solve(self, rhs):
        return sps.linalg.spsolve(self.matrix, rhs)

    def rebuild(self):
        self.nodes = []
        self.rhs_key = []
        self.rhs_components = []
        self.f_dependents = {}
        for comp in self.graph:
            if not isinstance(comp, Component):
                continue
            for node in comp.nodes:
                if node not in self.nodes:
                    self.nodes.append(node)
        diag = np.ones(2 * len(self.nodes))
        self.matrix = sps.diags(diag, format="dok", dtype=np.complex128)
        for comp in self.graph:
            if not isinstance(comp, Component):
                continue
            indices = []
            for node in comp.nodes:
                swap = False
                try:
                    idx = self.rhs_key.index(node + "i")
                    swap = True
                except ValueError:
                    idx = len(self.rhs_key)
                    self.rhs_key.append(node + "i")
                    self.rhs_key.append(node + "o")
                    self.rhs_components.append(comp)
                if swap:
                    indices.append(idx + 1)
                    indices.append(idx)
                else:
                    indices.append(idx)
                    indices.append(idx + 1)
            if hasattr(comp, "set_frequency"):
                comp.set_frequency(self.freq)
                self.f_dependents[comp] = indices
            m = comp.get_matrix()
            for i,j,v in zip(m.row, m.col, m.data):
                x = indices[j]
                y = indices[i]
                self.matrix[x, y] = v
        self.matrix = self.matrix.tocsc()

    def set_frequency(self, freq):
        self.freq = freq
        tmp = self.matrix.tolil()
        for comp, indices in self.f_dependents.items():
            comp.set_frequency(self.freq)
            m = comp.get_matrix()
            for i,j,v in zip(m.row, m.col, m.data):
                x = indices[j]
                y = indices[i]
                tmp[x, y] = v
        self.matrix = tmp.tocsc()
