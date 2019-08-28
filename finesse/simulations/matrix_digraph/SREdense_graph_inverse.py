# -*- coding: utf-8 -*-
"""
"""
from __future__ import division, print_function, unicode_literals
import collections
import numbers
import numpy as np
from . import SRABE_GE


from .utilities import (
    pre_purge_inplace,
    purge_inplace,
    check_seq_req_balance,
    #SRE_copy,
)

from .SREdense_numeric_inverse import SREdense_numeric_inverse


def matadd(A, B):
    """
    Matadd which broadcasts scalars and allows functional edges
    Addition of scalars is along the diagonal

    TODO: must allow for broper >dimesion2 sets of arrays
    """
    if callable(A):
        A = A()
    if callable(B):
        B = B()
    if isinstance(A, numbers.Number):
        if isinstance(B, numbers.Number):
            return A + B
        else:
            if len(B.shape) == 1:
                #then B 1d array interpreted as a diagonal matrix
                return A + B
            else:
                B = np.copy(B)
                #could be faster, but this doesn't assume commutativity
                B.flat[::B.shape[0]+1] = A + B.flat[::B.shape[0]+1]
                return B
    elif isinstance(B, numbers.Number):
        if len(A.shape) == 1:
            #then A 1d array interpreted as a diagonal matrix
            return A + B
        else:
            A = np.copy(A)
            #could be faster, but doesn't assume commutativity
            A.flat[::A.shape[0]+1] = A.flat[::A.shape[0]+1] + B
            return A
    else:
        if len(A.shape) == 1:
            if len(B.shape) == 1:
                return A + B
            else:
                #A is a diagonal, B is a matrix
                B = np.copy(B)
                #could be faster, but this doesn't assume commutativity
                B.flat[::B.shape[0]+1] = A + B.flat[::B.shape[0]+1]
                return B
        else:
            if len(B.shape) == 1:
                #A is a matrix, B is a diagonal
                A = np.copy(A)
                #could be faster, but doesn't assume commutativity
                A.flat[::A.shape[0]+1] = A.flat[::A.shape[0]+1] + B
                return A
            else:
                return A + B


def matmul(A, B):
    """
    Matmul which broadcasts scalars and allows functional edges
    """
    if callable(A):
        A = A()
    if callable(B):
        B = B()
    if isinstance(A, numbers.Number):
        if isinstance(B, numbers.Number):
            return A * B
        else:
            if len(B.shape) == 1:
                #B is a 1d array interpreted as a diagonal matrix
                #so broadcast in a way to implement that operation
                return A * B.reshape(-1, 1)
            else:
                return A * B
    elif isinstance(B, numbers.Number):
        return A * B
    else:
        if len(A.shape) == 1:
            #A is a 1d array interpreted as a diagonal matrix
            #so broadcast in a way to implement that operation
            return A.reshape(1, -1) * B
        else:
            return A @ B


def matinv(A):
    """
    Matmul which broadcasts scalars and allows functional edges
    """
    if callable(A):
        A = A()
    if isinstance(A, numbers.Number):
        return 1/A
    else:
        if len(A.shape) == 1:
            #it is a 1d array interpreted as a diagonal matrix
            return 1/A
        else:
            return np.linalg.inv(A)

def nullprint(*p):
    return

class SREDenseInverter(object):
    N_limit_rel = 100

    def __init__(
        self,
        seq, req, edges, sizes, inputs, outputs,
        vprint  = nullprint,
        matmul  = matmul,
    ):
        self.matmul = matmul
        self.sizes = sizes

        pre_purge_inplace(seq, req, edges)

        req_alpha = collections.defaultdict(set)
        seq_beta  = collections.defaultdict(set)
        seq_gamma = collections.defaultdict(set)

        if inputs is None:
            inputs = set(seq.keys())

        if outputs is None:
            outputs = set(req.keys())
        self.inputs = inputs
        self.outputs = inputs

        #first dress the input and output nodes
        for inode in inputs:
            winode = ('INPUT', inode)
            req_alpha[inode].add(winode)
            edges[winode, inode] = 1

        for onode in outputs:
            wonode = ('OUTPUT', onode)
            seq_beta[onode].add(wonode)
            edges[onode, wonode] = -1

        purge_inplace(
            seq        = seq,
            req        = req,
            seq_beta   = seq_beta,
            req_alpha  = req_alpha,
            edges   = edges,
        )

        if __debug__:
            check_seq_req_balance(seq, req, edges)

        self.seq            = seq
        self.req            = req
        self.req_alpha      = req_alpha
        self.seq_beta       = seq_beta
        self.seq_gamma      = seq_gamma
        self.edges          = edges
        self.SRABGE         = (seq, req, req_alpha, seq_beta, seq_gamma, edges)
        self.edges_changing = dict()
        self.nodes_exclude  = set()

    def set_changing_edges(self, elist):
        for ekey in elist:
            Mnode_fr, Mnode_to = ekey
            self.nodes_exclude.add(Mnode_fr)
            self.nodes_exclude.add(Mnode_to)
            if Mnode_to in self.seq[Mnode_fr]:
                edge = self.edges[ekey]
                self.edges[ekey] = 0
                self.edges_changing[edge] = edge
        return

    def simplify_linear(self):
        return

    def simplify_trivial(self):
        return SRABE_simplify_trivial(
            SRABGE = self.SRABGE,
            matinv = matinv,
            matmul = matmul,
            N_limit_rel = self.N_limit_rel,
            #vprint = print,
        )

    def plot_graph(self, fname):
        from .SRE_graphs import SRABGE_graph
        return SRABGE_graph(fname, self.SRABGE)

    def numeric_finish(self):
        seq_i, req_i, edge_map_i = SREdense_numeric_inverse(
            seq = self.seq,
            req = self.req,
            edges = self.edges,
            outputs = self.seq_beta.keys(),
            inputs = self.req_alpha.keys(),
        )

        #copy over the orignal in-to-out form matrix
        seq_beta_clean = collections.defaultdict(set)
        edges_clean = dict()
        for inode in self.inputs:
            winode = ('INPUT', inode)
            n_fr = winode
            for n_to in self.seq_gamma.get(n_fr, ()):
                edge = self.edges[n_fr, n_to]
                #print('adding edge', n_fr, n_to, edge)
                edges_clean[n_fr, n_to] = edge
                seq_beta_clean[n_fr].add(n_to)

        req_alpha2 = collections.defaultdict(set)
        edges_alpha = dict()
        #now, perform a multiply of the alphas with the inversion
        for node, sset in seq_i.items():
            for n_to in sset:
                edge2 = -edge_map_i[node, n_to]
                for n_fr in self.req_alpha[node]:
                    edge1 = self.edges[n_fr, node]
                    edge_prev = edges_alpha.get((n_fr, n_to), None)
                    if edge_prev is None:
                        edges_alpha[n_fr, n_to] = matmul(edge2, edge1)
                    else:
                        edges_alpha[n_fr, n_to] = matadd(matmul(edge2, edge1), edge_prev)
                    req_alpha2[n_to].add(n_fr)
        #now, perform a multiply with the betas
        for node, rset in req_alpha2.items():
            for n_to in self.seq_beta[node]:
                edge2 = self.edges[node, n_to]
                for n_fr in rset:
                    edge1 = edges_alpha[n_fr, node]
                    edge_prev = edges_clean.get((n_fr, n_to), None)
                    if edge_prev is None:
                        edges_clean[n_fr, n_to] = matmul(edge2, edge1)
                    else:
                        edges_clean[n_fr, n_to] = matadd(matmul(edge2, edge1), edge_prev)
                    seq_beta_clean[n_fr].add(n_to)
        del req_alpha2
        del edges_alpha

        #now unwrap the nodes
        unwrapped_edge_map = dict()
        unwrapped_seq_map  = collections.defaultdict(set)
        unwrapped_req_map  = collections.defaultdict(set)

        for inode in self.inputs:
            winode = ('INPUT', inode)
            #Could get exceptions here if we don't purge and the input maps have spurious
            #outputs (nodes with no seq) other than the wrapped ones generated here
            for wonode in seq_beta_clean[winode]:
                k, onode = wonode
                assert(k == 'OUTPUT')
                #the sorting is because the dense matrices are already in the
                #canonical ordering for the key groups. That was preserved from the
                #original construction of the dense matrices out of the KeyGroup
                unwrapped_edge_map[inode, onode] = edges_clean[winode, wonode]
                unwrapped_seq_map[inode].add(onode)
                unwrapped_req_map[onode].add(inode)

        #return SRE
        return (
            unwrapped_seq_map,
            unwrapped_req_map,
            unwrapped_edge_map,
        )


def SRABE_simplify_trivial(
    SRABGE,
    matmul,
    matinv,
    N_limit_rel,
    vprint = nullprint,
):
    seq, req, req_alpha, seq_beta, seq_gamma, edges, = SRABGE

    dsets = traverse_simple_diagonals_reqs(SRABGE)
    reduced_any = False

    for node in dsets["low_edge_nodes"]:
        if len(req.get(node, ())) > 2:
            continue

        vprint("REDUCING: ", node)

        if SRABE_GE.reduceGE_testing(
            SRABGE,
            node = node,
            matinv = matinv,
            matmul = matmul,
            matadd = matadd,
            N_limit_rel = N_limit_rel,
        ):
            vprint("SUCCESS: ", node)
        else:
            vprint("FAIL: ", node)
        reduced_any = True

    for node in dsets["diags_1"]:
        if node not in req.get(node, ()):
            continue
        diag = edges[node, node]
        if isinstance(diag, numbers.Number):
            if diag == 1:
                pass
            elif diag == -1:
                pass
        else:
            continue

        vprint("REDUCING: ", node)

        if SRABE_GE.reduceGE_testing(
            SRABGE,
            node = node,
            matinv = matinv,
            matmul = matmul,
            matadd = matadd,
            N_limit_rel = N_limit_rel,
        ):
            vprint("SUCCESS: ", node)
        else:
            vprint("FAIL: ", node)
        reduced_any = True

    return reduced_any


def traverse_simple_diagonals_reqs(SRABGE):
    (seq, req, req_alpha, seq_beta, seq_gamma, edges) = SRABGE

    low_edge_nodes = set()
    diags_1 = set()
    for node, rset in req.items():
        if node not in rset:
            #if there is no diagonal, then we cannot remove the node without
            #a pivot or Q-op
            continue
        if len(rset) <= 2:
            low_edge_nodes.add(node)
        diag = edges[node, node]
        if isinstance(diag, numbers.Number):
            if diag == 1:
                diags_1.add(node)
            elif diag == -1:
                diags_1.add(node)
    return dict(
        low_edge_nodes = low_edge_nodes,
        diags_1 = diags_1,
    )

