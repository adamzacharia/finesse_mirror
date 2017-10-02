from collections import defaultdict
import numpy as np
from pykat import finesse

# adapted from:
# https://stackoverflow.com/questions/19472530/representing-graphs-data-structure-in-python
class Graph(object):
    """A simple, directed Graph data structure."""
    def __init__(self, configuration):
        self.__graph = defaultdict(set)
        self._link_configuration(configuration)
    def _link_configuration(self, config):
        for vertex1, vertex2 in config:
            self.add_connection(vertex1, vertex2)
    def add_connection(self, vertex1, vertex2):
        """Add a directional connecting edge between
        `vertex1` and `vertex2`, with the direction
        of the edge specified as from `vertex1` to
        `vertex2`.

        Parameters
        ----------
        vertex1
        vertex2
        """
        self.__graph[vertex1].add(vertex2)
    def display(self):
        for key, value in self.__graph.items():
            print(key + " : ")
            print(value)

# TODO: add optional argument for (estimated) number of
# optical components in given configuration such that
# we can use np.array instead of lists for e.g. local
# parameter `config`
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
    A `Graph` (directed) representing the optical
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
    assert isinstance(fcode, str)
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
        ls_size = len(line_split)
        # TODO: determine what to do in the case of an
        # asterisk node
        nodelist = []
        #nodelist = np.zeros(4, dtype=str)
        # several if-statement bodies here are identical,
        # however will end up varying once properties are
        # required for storage
        if line_split[0] == 'l': # laser
            node = line_split[ls_size-1]
            nodelist.append(node)
        elif line_split[0] == 'sq': # squeezer
            node = line_split[ls_size-1]
            nodelist.append(node)
        elif line_split[0] == 'm': # mirror
            node1 = line_split[ls_size-2]
            node2 = line_split[ls_size-1]
            nodelist += node1, node2
        elif line_split[0] == 's': # space
            node1 = line_split[ls_size-2]
            node2 = line_split[ls_size-1]
            nodelist += node1, node2
        elif line_split[0] == 'isol': # isolator
            node1 = line_split[ls_size-2]
            node2 = line_split[ls_size-1]
            nodelist += node1, node2
        elif line_split[0] == 'mod': # modulator
            node1 = line_split[ls_size-2]
            node2 = line_split[ls_size-1]
            nodelist += node1, node2
        elif line_split[0] == 'lens': # lens
            node1 = line_split[ls_size-2]
            node2 = line_split[ls_size-1]
            nodelist += node1, node2
        elif line_split[0] == 'bs': # beam splitter
            node1 = line_split[ls_size-4]
            node2 = line_split[ls_size-3]
            node3 = line_split[ls_size-2]
            node4 = line_split[ls_size-1]
            nodelist += node1, node2, node3, node4
        else: # not a component, skip to next line
            continue
        # TODO: add statements for other component types
        # and figure out what to do in case of detectors
        for connected in _find_node_refs(fcode_lines, comp_name, nodelist):
            config.append((comp_name, connected))
    return Graph(config)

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

# detectors
pd P_trns1 n7
pd P_trns2 n10
pd P_refl n1
"""
    config = build_graph(basecode)
    config.display()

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
