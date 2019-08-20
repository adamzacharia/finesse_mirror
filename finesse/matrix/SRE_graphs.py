# -*- coding: utf-8 -*-
#Code originally from phasor2, Lee McCuller (Apache license v2.0)
#modified to include some additional documentation
"""
"""
from __future__ import division, print_function, unicode_literals
import pygraphviz as pgv

def SRE_graph(
    fname,
    SRE,
    verbose = False,
):
    """
    Plotting routine to see the digraph of a matrix
    """
    seq, req, edges = SRE
    return SRABGE_graph(
        fname,
        (seq, req, dict(), dict(), dict(), edges),
        verbose = verbose,
    )

def SRABGE_graph(
    fname,
    SRABGE,
    verbose = False,
):
    seq, req, req_alpha, seq_beta, seq_gamma, edge_map, = SRABGE

    G = pgv.AGraph(
        directed = True,
        rankdir = 'LR',
    )

    def keyfunc(v):
        if isinstance(v, tuple):
            return ',\n'.join(str(i) for i in v)
        return v

    def namefunc(v):
        if isinstance(v, tuple):
            return ',\n'.join(str(i) for i in v)
        return v

    for m_to in sorted(req_alpha, key = keyfunc):
        rset = req_alpha[m_to]
        for m_fr in sorted(rset, key = keyfunc):
            G.add_edge(namefunc(m_fr), namefunc(m_to))

    for m_fr in sorted(seq, key = keyfunc):
        sset = seq[m_fr]
        for m_to in sorted(sset, key = keyfunc):
            G.add_edge(namefunc(m_fr), namefunc(m_to))

    for m_fr in sorted(seq_beta, key = keyfunc):
        sset = seq_beta[m_fr]
        for m_to in sorted(sset, key = keyfunc):
            G.add_edge(namefunc(m_fr), namefunc(m_to))

    for m_fr in sorted(seq_gamma, key = keyfunc):
        sset = seq_gamma[m_fr]
        for m_to in sorted(sset, key = keyfunc):
            G.add_edge(namefunc(m_fr), namefunc(m_to))

    if fname is not None:
        G.draw(fname, prog = 'dot')
    return G


