"""Functions to aid manipulation of networkx graphs""" 
import networkx as nx
import collections

def flip_dict(dd):
    """Swap kay-value in a dictionary"""
    outdd = collections.defaultdict(list)
    for k,v in dd.items():
        outdd[v].append(k)
    return dict(outdd)

def get_sink_nodes(G):
    '''A sink node is a node with no outgoing edges.
    '''
    out_degree_dict = flip_dict(dict(G.out_degree))
    try:
        sink_nodes = out_degree_dict[0]
    except KeyError:
        sink_nodes = []
    return sink_nodes

def get_source_nodes(G):
    '''A source node is a node with no incoming edges.
    '''
    in_degree_dict = flip_dict(dict(G.in_degree))
    try:
        source_nodes = in_degree_dict[0]
    except KeyError:
        source_nodes = []
    return source_nodes

def get_orphan_nodes(G):
    '''An orphan node is a node with no edges.
    '''
    in_degree_dict = flip_dict(dict(G.in_degree))
    out_degree_dict = flip_dict(dict(G.out_degree))
    try:
        orphan_nodes = list(set(in_degree_dict[0]) & set(out_degree_dict[0]))
    except KeyError:
        orphan_nodes = []
    return orphan_nodes

def copy_graph(G):
    '''A trick I often see in networkx's codebase to copy a graph.
    type(G) returns the class of G (e.g. nx.DiGraph) which can accept a graph to
    make a copy of.
    Useful for writing 'pure' functions on graphs.
    '''
    return type(G)(G)

def remove_sinks(G, recursive=True, inplace=False):
    '''Removes nodes with out degree 0 from graph G.
    Sometimes removing a out degree 0 node creates a new out degree 0 node.
    So it is necessary to remove out degree 0 nodes recursively.
    '''
    if not inplace:
        G = copy_graph(G)
    sink_nodes = get_sink_nodes(G)
    if sink_nodes == []:
        # Graph has no sink nodes; break recursion 
        return G
    G.remove_nodes_from(sink_nodes)
    if recursive:
        return remove_sinks(G, recursive=True)
    return G

def remove_sources(G, recursive=True, inplace=False):
    '''Removes nodes with in degree 0 from graph G.
    Sometimes removing a in degree 0 node creates a new in degree 0 node.
    So it is necessary to remove in degree 0 nodes recursively.
    '''
    if not inplace:
        G = copy_graph(G)
    source_nodes = get_source_nodes(G)
    if source_nodes == []:
        # Graph has no sink nodes; break recursion 
        return G
    G.remove_nodes_from(source_nodes)
    if recursive:
        return remove_sources(G, recursive=True)
    return G

def remove_orphans(G, inplace=False):
    '''Removes nodes with in and out degree 0 from graph G.
    This should not need to be recursive.
    '''
    if not inplace:
        G = copy_graph(G)
    orphan_nodes = get_orphan_nodes(G) 
    if len(orphan_nodes) > 0:
        G.remove_nodes_from(orphan_nodes)
    return G