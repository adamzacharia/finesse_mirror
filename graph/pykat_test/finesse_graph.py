from collections import defaultdict
import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
import copy
from pykat import finesse
from pykat.components import *
from pykat.detectors import *

# TODO: add optional argument for (estimated) number of
# optical components in given configuration such that
# we can use np.array instead of lists for e.g. local
# parameter `config` -- issue here is we don't know how
# many connections each component will have, so not sure
# if this can be done in any precise way
def build_graph(kat):
    """Reads a string of Finesse code and
    builds the configuration into a directed
    graph.

    Parameters
    ----------
    fcode : str

      Finesse code block.

    Returns
    -------
    A `nx.DiGraph` representing the optical
    configuration given in `fcode`.
    """
    def _find_node_refs(comp, comp_list):
        """Finds all the references to the components in comp_list
        that are connected to comp, excluding comp itself.

        Parameters
        ----------
        comp : object

            Component to search for connections to.

        comp_list : list[object]

            List of components to search through.

        Returns
        -------
        A list of all components connected to `comp`.
        """
        connected_comps = []
        node_list = comp.nodes
        for node in node_list:
            for _, other in comp_list.items():
                if other == comp:
                    continue
                other_node_list = other.nodes
                if node in other_node_list:
                    connected_comps.append(other)
        return connected_comps

    config = []
    comp_list = kat._kat__components

    # TODO: figure out what to do in case of detectors
    for _, comp in comp_list.items():
        for connected in _find_node_refs(comp, comp_list):
            print("({}, {})".format(comp, connected))
            config.append((comp, connected))
    graph = nx.DiGraph(config)

    # Break the graph on Photodiodes and Beamsplitters, so we have condensable
    # groups
    # TODO: Probably make a base class for break components, for easy
    # searching
    for _, comp in comp_list.items():
        if isinstance(comp, pd) or isinstance(comp, beamSplitter):
            neighbors = []
            for node in graph.neighbors(comp):
                neighbors.append(node)
            if len(neighbors) > 2:
                for n1 in neighbors:
                    for n2 in neighbors:
                        #break
                        if graph.has_edge(n1, n2):
                            graph.remove_edge(n1, n2)
                        if graph.has_edge(n2, n1):
                            graph.remove_edge(n2, n1)
                        if graph.has_edge(n1, comp):
                            graph.remove_edge(n1, comp)
                        if graph.has_edge(n2, comp):
                            graph.remove_edge(n2, comp)
                        if graph.has_edge(comp, n1):
                            graph.remove_edge(comp, n1)
                        if graph.has_edge(comp, n2):
                            graph.remove_edge(comp, n2)
    print ([len(c) for c in
        sorted(nx.connected_components(nx.to_undirected(graph)), key=len,
        reverse=True)])
    return graph

def test1_build_graph():
    kat = finesse.kat()
    code = """
l laser 1 0 n0
s s1 1 n0 n1

bs bs1 0.5 0.5 0 45 n1 n2 n3 n4

# cavity 1
m itm1 0.986 0.014 0 n2 n5
s scv1 3994.5 n5 n6
m etm1 0.999995 0.000005 0 n6 n7

# cavity 2
m itm2 0.986 0.014 0 n3 n8
s scv2 3994.5 n8 n9
m etm2 0.999995 0.000005 0 n9 n10

# detector (fake numbers)
s sout 10 n4 n11
m srm  0.99 0.01 0 n11 n12
pd power n9
"""
    kat.parseCommands(code)
    graph = build_graph(kat)
    nx.draw_spring(graph,
            node_size=500,
            with_labels=True,
            font_weight='bold')
    plt.show()

test1_build_graph()

## outputs:
##
## laser : {'s1'}
## s1 : {'bs1', 'laser'}
## bs1 : {'itm1', 's1', 'itm2'}
## itm1 : {'bs1', 'scv1'}
## scv1 : {'etn1', 'itm1'}
## etm1 : {'scv1'}
## itm2 : {'bs1', 'scv2'}
## scv2 : {'etm2', 'itm2'}
## etm2 : {'scv2'}
##
