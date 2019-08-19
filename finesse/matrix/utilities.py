# -*- coding: utf-8 -*-
"""
"""
from __future__ import division, print_function, unicode_literals
from collections import defaultdict


def SRE_matrix_mult(sreL, sreR):
    seqL, reqL, edges_L = sreL
    seqR, reqR, edges_R = sreR

    seq = dict()
    req = dict()
    edges = dict()

    for k_mid, mseq in seqR.items():
        if not mseq:
            continue
        for k_from in reqL[k_mid]:
            eL = edges_L[k_from, k_mid]
            seq.setdefault(k_from, set())
            for k_to in mseq:
                if k_to not in seqR[k_mid]:
                    continue
                eR = edges_R[k_mid, k_to]
                if k_to in seq[k_from]:
                    edges[k_from, k_to] = edges[k_from, k_to] + eL @ eR
                else:
                    edges[k_from, k_to] = eL @ eR
                    seq[k_from].add(k_to)
                    req.setdefault(k_to, set()).add(k_from)

    if __debug__:
        SRE_check((seq, req, edges))
    return seq, req, edges


def SRE_check(sre):
    seq, req, edges = sre
    for node in req:
        for rnode in req[node]:
            assert(node in seq[rnode])
    for node in seq:
        for snode in seq[node]:
            assert(node in req[snode])
            edges[node, snode]


def SRE_copy(sre):
    Oseq, Oreq, Oedges = sre
    seq = defaultdict(set)
    req = defaultdict(set)
    for k, s in Oseq.items():
        seq[k] = set(s)
    for k, s in Oreq.items():
        req[k] = set(s)
    edges = dict(Oedges)
    return seq, req, edges
