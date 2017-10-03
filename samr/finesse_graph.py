from collections import defaultdict
import numpy as np
import matplotlib.pyplot as plt
from pykat import finesse
import networkx as nx

# TODO: add optional argument for (estimated) number of
# optical components in given configuration such that
# we can use np.array instead of lists for e.g. local
# parameter `config` -- issue here is we don't know how
# many connections each component will have, so not sure
# if this can be done in any precise way
def build_graph(fcode):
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
    def _find_node_refs(fcode_lines, comp, nodelist):
        """Finds all the references to the nodes
        in `nodelist` within the Finesse code block,
        exluding those associated with `comp`.

        Parameters
        ----------
        fcode_lines : str

            Finesse code block.

        comp : str

            Component name to exclude from search.

        nodelist : list

            List of nodes to find references for.

        Returns
        -------
        A list of all component names connected to `comp`
        via the node(s) in `nodelist`.
        """
        def _contains_node(lsplit, nodes):
            for text in lsplit:
                for node in nodes:
                    if text == node:
                        return True
            return False
        connected_comps = []
        for line in fcode_lines:
            lsplit = line.split(sep=' ')
            if lsplit[0] == '' or lsplit[1] == comp:
                continue
            if _contains_node(lsplit, nodelist):
                connected_comps.append(lsplit[1])
        return connected_comps
    def _obtain_nodes(lsplit, cmdict):
        try:
            num = cmdict[lsplit[0]]
        except KeyError:
            return []
        ls_size = len(lsplit)
        nodelist = []
        for idx in np.arange(num):
            node = lsplit[ls_size-(idx+1)]
            nodelist.append(node)
        return nodelist
    assert isinstance(fcode, str)
    # maps components to numbers of nodes
    comp_num_dict = {'l' : 1, 'sq' : 1,
                     'm' : 2, 's' : 2,
                     'isol' : 2, 'mod' : 2,
                     'lens' : 2, 'bs' : 4}
    fcode_lines = fcode.splitlines()
    config = []
    for line in fcode_lines:
        # trim leading and trailing whitespace
        line = line.strip()
        line_split = line.split(' ')
        # empty line or comment
        if line_split[0] == '' or line_split[0] == '#':
            continue
        comp_name = line_split[1]
        # TODO: determine what to do in the case of an
        # asterisk node
        nodelist = _obtain_nodes(line_split, comp_num_dict)
        if len(nodelist) == 0:
            continue
        # TODO: figure out what to do in case of detectors
        for connected in _find_node_refs(fcode_lines, comp_name, nodelist):
            config.append((comp_name, connected))
    return nx.DiGraph(config)

def test1_build_graph():
    base = finesse.kat()
    base.verbose = False
    basecode = """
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
"""
    config = build_graph(basecode)
    nx.draw_networkx(config,
                     pos=nx.drawing.layout.spectral_layout(config),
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
