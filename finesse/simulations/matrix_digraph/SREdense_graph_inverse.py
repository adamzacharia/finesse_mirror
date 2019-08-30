# -*- coding: utf-8 -*-
"""
"""
from __future__ import division, print_function, unicode_literals
import collections
import numbers
import numpy as np
import scipy.sparse
import scipy.sparse.linalg
import copy
from . import SRABE_GE

from finesse.cmatrix import KLUMatrix

from .utilities import (
    pre_purge_inplace,
    purge_inplace,
    check_seq_req_balance,
    dictset_copy,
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
            C = A + B
        else:
            if len(B.shape) == 1:
                #then B 1d array interpreted as a diagonal matrix
                C = A + B
            else:
                B = np.copy(B)
                #could be faster, but this doesn't assume commutativity
                B.reshape(-1)[::B.shape[0]+1] = A + B.reshape(-1)[::B.shape[0]+1]
                C = B
    elif isinstance(B, numbers.Number):
        if len(A.shape) == 1:
            #then A 1d array interpreted as a diagonal matrix
            C = A + B
        else:
            A = np.copy(A)
            #could be faster, but doesn't assume commutativity
            A.reshape(-1)[::A.shape[0]+1] = A.reshape(-1)[::A.shape[0]+1] + B
            C = A
    else:
        if len(A.shape) == 1:
            if len(B.shape) == 1:
                C = A + B
            else:
                #A is a diagonal, B is a matrix
                B = np.copy(B)
                #could be faster, but this doesn't assume commutativity
                B.reshape(-1)[::B.shape[0]+1] = A + B.reshape(-1)[::B.shape[0]+1]
                C = B
        else:
            if len(B.shape) == 1:
                #A is a matrix, B is a diagonal
                A = np.copy(A)
                #could be faster, but doesn't assume commutativity
                A.reshape(-1)[::A.shape[0]+1] = A.reshape(-1)[::A.shape[0]+1] + B
                C = A
            else:
                C = A + B
    return C


def matmul(A, B):
    """
    Matmul which broadcasts scalars and allows functional edges
    """
    if callable(A):
        A = A()
    if callable(B):
        B = B()
    if isinstance(A, numbers.Number):
        C = A * B
    else:
        if isinstance(B, numbers.Number):
            C = A * B
        else:
            if len(A.shape) == 1:
                if len(B.shape) == 1:
                    C = A * B
                else:
                    #A is a 1d array interpreted as a diagonal matrix
                    #so broadcast in a way to implement that operation
                    C = A.reshape(-1, 1) * B
            else:
                if len(B.shape) == 1:
                    C = A * B.reshape(1, -1)
                else:
                    C = A @ B
    return C


def matinv(A):
    """
    Matmul which broadcasts scalars and allows functional edges
    """
    if callable(A):
        A = A()
    if isinstance(A, numbers.Number):
        C = 1/A
    else:
        if len(A.shape) == 1:
            #it is a 1d array interpreted as a diagonal matrix
            C = 1/A
        else:
            C = np.linalg.inv(A)
    return C


def nullprint(*p):
    return


class SREDenseInverter(object):
    N_limit_rel = 100
    safe_GE = True

    def __init__(
        self,
        seq, req, edges, sizes, inputs, outputs,
        vprint  = nullprint,
        matmul  = matmul,
    ):

        pre_purge_inplace(seq, req, edges)

        req_alpha = collections.defaultdict(set)
        seq_beta  = collections.defaultdict(set)
        seq_gamma = collections.defaultdict(set)

        if inputs is None:
            inputs = set(seq.keys())

        if outputs is None:
            outputs = set(req.keys())

        #first dress the input and output nodes
        for inode in inputs:
            winode = ('INPUT', inode)
            req_alpha[inode].add(winode)
            edges[winode, inode] = 1

        for onode in outputs:
            wonode = ('OUTPUT', onode)
            seq_beta[onode].add(wonode)
            edges[onode, wonode] = -1

        #purge_inplace(
        #    seq       = seq,
        #    req       = req,
        #    seq_beta  = seq_beta,
        #    req_alpha = req_alpha,
        #    edges     = edges,
        #)

        if __debug__:
            check_seq_req_balance(seq, req, edges)

        self.matmul         = matmul
        self.matadd         = matadd
        self.matinv         = matinv
        self.sizes          = sizes
        self.inputs         = inputs
        self.outputs        = outputs
        self.seq            = seq
        self.req            = req
        self.req_alpha      = req_alpha
        self.seq_beta       = seq_beta
        self.seq_gamma      = seq_gamma
        self.edges          = edges
        self.SRABGE         = (seq, req, req_alpha, seq_beta, seq_gamma, edges)
        self.edges_changing = dict()
        self.nodes_exclude  = set()

    def __copy__(self):
        other = self.__class__.__new__(self.__class__)
        #doesn't modify these
        other.matmul         = self.matmul
        other.matadd         = self.matadd
        other.matinv         = self.matinv
        other.sizes          = self.sizes
        other.inputs         = self.inputs
        other.outputs        = self.outputs
        #will modify these (so copy them)
        other.seq            = dictset_copy(self.seq)
        other.req            = dictset_copy(self.req)
        other.req_alpha      = dictset_copy(self.req_alpha)
        other.seq_beta       = dictset_copy(self.seq_beta)
        other.seq_gamma      = dictset_copy(self.seq_gamma)
        other.edges          = copy.copy(self.edges)
        other.edges_changing = copy.copy(self.edges_changing)
        other.nodes_exclude  = copy.copy(self.nodes_exclude)
        other.SRABGE         = (
            other.seq,
            other.req,
            other.req_alpha,
            other.seq_beta,
            other.seq_gamma,
            other.edges
        )
        return other

    def set_changing_edges(self, elist):
        for ekey in elist:
            Mnode_fr, Mnode_to = ekey
            self.nodes_exclude.add(Mnode_fr)
            self.nodes_exclude.add(Mnode_to)
            if Mnode_to in self.seq[Mnode_fr]:
                edge = self.edges[ekey]
                self.edges[ekey] = 0
                self.edges_changing[ekey] = edge
        return

    def reinject_changed_edges(self, edges):
        """
        The changed edges were all set to zero to be populated at this stage
        """
        #from icecream import ic
        for ekey in self.edges_changing.keys():
            edge_new = edges[ekey]
            edge_old = self.edges[ekey]
            self.edges[ekey] = self.matadd(edge_new, edge_old)
            #ic(ekey, edge_old, edge_new)

        self.edges_changing.clear()
        self.nodes_exclude.clear()
        return

    def simplify_trivial(self):
        return SRABE_simplify_trivial(
            SRABGE      = self.SRABGE,
            matinv      = self.matinv,
            matmul      = self.matmul,
            matadd      = self.matadd,
            exclude     = self.nodes_exclude,
            safe_GE     = self.safe_GE,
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
            node_sizes = self.sizes,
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
                        edges_alpha[n_fr, n_to] = self.matmul(edge2, edge1)
                    else:
                        edges_alpha[n_fr, n_to] = self.matadd(matmul(edge2, edge1), edge_prev)
                    req_alpha2[n_to].add(n_fr)
        #now, perform a multiply with the betas
        for node, rset in req_alpha2.items():
            for n_to in self.seq_beta[node]:
                edge2 = self.edges[node, n_to]
                for n_fr in rset:
                    edge1 = edges_alpha[n_fr, node]
                    edge_prev = edges_clean.get((n_fr, n_to), None)
                    if edge_prev is None:
                        edges_clean[n_fr, n_to] = self.matmul(edge2, edge1)
                    else:
                        edges_clean[n_fr, n_to] = self.matadd(matmul(edge2, edge1), edge_prev)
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

    def partial_reduce_to_CSC(
        self,
        inputs_offsets   = None,
        internal_offsets = None,
        outputs_offsets  = None,
    ):
        def offsets_gen(nset):
            offsets = dict()
            idx = 0
            for Mnode in nset:
                offsets[Mnode] = idx
                idx += self.sizes[Mnode]
            offsets['size'] = idx
            return offsets

        if inputs_offsets is None:
            inputs_offsets = offsets_gen(self.inputs)
        else:
            inputs_offsets['size']  = max(v + self.sizes[n] for n, v in inputs_offsets.items())

        if outputs_offsets is None:
            outputs_offsets = offsets_gen(self.outputs)
        else:
            outputs_offsets['size']  = max(v + self.sizes[n] for n, v in outputs_offsets.items())

        internalKLUfidx = []
        if internal_offsets is None:
            #need to duplicate the offsets gen code to generate a KLU matrix
            #at the same time
            internal_nodes = set(self.seq.keys()) | set(self.req.keys())
            internal_offsets = dict()
            internal_idx = 0
            internalKLU = KLUMatrix('partial solve')
            edgesKLU = dict()
            for Mnode in internal_nodes:
                internal_offsets[Mnode] = internal_idx
                size = self.sizes[Mnode]
                internal_idx += self.sizes[Mnode]
                fidx = len(internalKLUfidx)
                internalKLUfidx.append(Mnode)
                edge = self.edges.get((Mnode, Mnode), None)
                edge = np.asarray(edge)

                if len(edge.shape) == 0:
                    is_diagonal = True
                elif len(edge.shape) == 1:
                    is_diagonal = True
                else:
                    is_diagonal = False

                mat = internalKLU.add_diagonal_elements(
                    size, fidx,
                    f"I={Mnode}",
                    is_diagonal = is_diagonal
                )
                edgesKLU[Mnode, Mnode] = mat
            internal_offsets['size'] = internal_idx
        else:
            internalKLU = KLUMatrix('partial solve')
            edgesKLU = dict()
            for Mnode in sorted(internal_offsets.keys(), key = lambda k : internal_offsets[k]):
                size = self.sizes[Mnode]
                fidx = len(internalKLUfidx)
                internalKLUfidx.append(Mnode)
                edge = self.edges.get((Mnode, Mnode), None)
                edge = np.asarray(edge)

                if len(edge.shape) == 0:
                    is_diagonal = True
                elif len(edge.shape) == 1:
                    is_diagonal = True
                else:
                    is_diagonal = False

                mat = internalKLU.add_diagonal_elements(
                    size, fidx,
                    f"I={Mnode}",
                    is_diagonal = is_diagonal
                )
                edgesKLU[Mnode, Mnode] = mat
            internal_offsets['size']  = max(v + self.sizes[n] for n, v in internal_offsets.items())
        internal_node2fidx = {n: i for i, n in enumerate(internalKLUfidx)}

        def iter_gamma():
            yield outputs_offsets['size'], inputs_offsets['size']
            for inode in self.inputs:
                winode = ('INPUT', inode)
                n_fr   = winode
                idx_fr = inputs_offsets[inode]
                size_fr = self.sizes[inode]
                for n_to in self.seq_gamma.get(n_fr, ()):
                    #unwrap the output node
                    onode = n_fr[1]
                    idx_to = outputs_offsets[onode]
                    edge = self.edges[n_fr, n_to]
                    yield idx_fr, idx_to, size_fr, edge
        gammaCSC = to_csc(iter_gamma())

        def build_sum():
            for n_fr, sset in self.seq.items():
                for n_to in sset:
                    edgeO = self.edges[n_fr, n_to]
                    edgeC = self.edges_changing.get((n_fr, n_to), None)
                    if edgeC is None:
                        edge = edgeO
                    else:
                        edge = self.matadd(edgeO, edgeC)

                    if isinstance(edge, numbers.Number):
                        is_diagonal = True
                    else:
                        if len(edge.shape) == 1:
                            is_diagonal = True
                        else:
                            is_diagonal = False

                    if n_to == n_fr:
                        continue
                    #what about the actual diagonal
                    if is_diagonal:
                        mat = internalKLU.get_sub_diagonal_view(
                            internal_node2fidx[n_fr],
                            internal_node2fidx[n_to],
                            str((n_to, n_fr)),
                        )
                    else:
                        mat = internalKLU.get_sub_matrix_view(
                            internal_node2fidx[n_fr],
                            internal_node2fidx[n_to],
                            str((n_to, n_fr)),
                        )
                    edgesKLU[n_fr, n_to] = mat
        build_sum()

        def iter_alpha():
            yield internal_offsets['size'], inputs_offsets['size']
            for n_to, rset in self.req_alpha.items():
                idx_to = internal_offsets[n_to]
                size_to = self.sizes[n_to]
                for n_fr in rset:
                    inode = n_fr[1]
                    idx_fr = inputs_offsets[inode]
                    edge = self.edges[n_fr, n_to]
                    yield idx_fr, idx_to, size_to, edge
        alphaCSC = to_csc(iter_alpha())

        def iter_beta():
            yield outputs_offsets['size'], internal_offsets['size']
            for n_fr, sset in self.seq_beta.items():
                idx_fr = internal_offsets[n_fr]
                size_fr = self.sizes[n_fr]
                for n_to in sset:
                    onode = n_to[1]
                    idx_to = outputs_offsets[onode]
                    edge = self.edges[n_fr, n_to]
                    yield idx_fr, idx_to, size_fr, edge
        betaCSC = to_csc(iter_beta())

        internalKLU.construct()

        edges_filled = set()
        def fill_sum():
            #make a function just to have a private namespace
            for (n_fr, n_to), M_klu in edgesKLU.items():
                edgeO = self.edges[n_fr, n_to]
                edgeC = self.edges_changing.get((n_fr, n_to), None)
                if edgeC is None:
                    edge = edgeO
                else:
                    edge = self.matadd(edgeO, edgeC)
                edge = np.asarray(edge)

                edges_filled.add((n_fr, n_to))
                mat = edgesKLU[n_fr, n_to]
                #print(n_fr, n_to, edge, mat)
                edge = np.asarray(edge)
                if len(mat.shape) == len(edge.shape):
                    mat[:] = np.asarray(edge)
                elif len(edge.shape) > len(mat.shape):
                    raise RuntimeError("Cannot Broadcast")
                else:
                    edge = np.broadcast_to(edge, mat.shape)
                    edge = np.asarray(edge, dtype = complex)
                    if len(mat.shape) == 2:
                        mat[:] = edge
                    else:
                        mat[:] = edge
        fill_sum()
        #print("BOOM?", set(edgesKLU.keys()) - edges_filled)

        if alphaCSC.shape[1] != 1:
            raise RuntimeError("KLU doesn't support multiple RHS yet")
        coo = alphaCSC.tocoo()
        def setup_rhs():
            internalKLU.clear_rhs()
            for idxR, val in zip(coo.row, coo.data):
                internalKLU.set_rhs(idxR, val)
        setup_rhs()
        internalKLU.factor()

        return SREDensePresolved(
            setup_rhs      = setup_rhs,
            sumKLU         = internalKLU,
            edgesKLU       = edgesKLU,
            betaCSC        = betaCSC,
            gammaCSC       = gammaCSC,
            offsets_out    = outputs_offsets,
            edges_original = self.edges,
            sizes          = self.sizes,
            edges          = set(self.edges_changing.keys()),
            matadd         = self.matadd,
        )


class SREDensePresolved(object):
    def __init__(
            self,
            setup_rhs,
            sumKLU,
            edgesKLU,
            betaCSC,
            gammaCSC,
            edges,
            edges_original,
            offsets_out,
            sizes,
            matadd,
    ):
        self.setup_rhs = setup_rhs
        self.matadd         = matadd
        self.sumKLU         = sumKLU
        self.edgesKLU       = edgesKLU
        self.betaCSC        = betaCSC
        self.gammaCSC       = gammaCSC
        self.edges          = edges
        self.edges_original = edges_original
        self.offsets_out    = offsets_out
        self.sizes          = sizes
        return

    def update_solve(self, edges):
        def update_sum():
            for ekey in self.edges:
                edgeC = edges[ekey]
                edgeO = self.edges_original[ekey]
                edge = self.matadd(edgeC, edgeO)
                n_fr, n_to = ekey

                mat = self.edgesKLU[n_fr, n_to]
                #print(n_fr, n_to, edge, mat)
                edge = np.asarray(edge)
                if mat.shape == edge.shape:
                    mat[:] = np.asarray(edge)
                elif len(edge.shape) > len(mat.shape):
                    raise RuntimeError("Cannot Broadcast")
                else:
                    edge = np.broadcast_to(edge, mat.shape)
                    edge = np.asarray(edge, dtype = complex)
                    if len(mat.shape) == 2:
                        mat[:] = edge
                    else:
                        mat[:] = edge

        self.setup_rhs()
        update_sum()
        self.sumKLU.refactor()

        out = self.sumKLU.solve().reshape(-1, 1)
        out = scipy.sparse.csc_matrix(out)
        out = np.asarray((self.betaCSC @ out + self.gammaCSC).todense()).reshape(-1)
        self.out = out
        return None


def SRABE_simplify_trivial(
    SRABGE,
    matmul,
    matadd,
    matinv,
    N_limit_rel,
    safe_GE = True,
    exclude = set(),
    vprint = nullprint,
):
    seq, req, req_alpha, seq_beta, seq_gamma, edges, = SRABGE

    dsets = traverse_simple_diagonals_reqs(SRABGE)
    reduced_any = False

    if safe_GE:
        GE_func = SRABE_GE.reduceGE_testing
    else:
        GE_func = SRABE_GE.reduceGE

    for node in dsets["low_edge_nodes"]:
        if node in exclude:
            continue
        if len(req.get(node, ())) > 2:
            continue

        vprint("REDUCING: ", node)

        if GE_func(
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
        if node in exclude:
            continue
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

        if GE_func(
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


def to_csc(edge_iter):
    rows = []
    cols = []
    data = []
    #first iteration is the final shape
    shape_rows, shape_cols = next(edge_iter)
    for idx_in, idx_out, size_in, edge in edge_iter:
        if isinstance(edge, numbers.Number):
                data.append(edge * np.ones((size_in,), dtype = np.complex))
                rows.append(np.arange(size_in) + idx_out)
                cols.append(np.arange(size_in) + idx_in)
        else:
            if len(edge.shape) == 1:
                data.append(edge)
                rows.append(np.arange(len(edge)) + idx_out)
                cols.append(np.arange(len(edge)) + idx_in)
            else:
                coo = scipy.sparse.coo_matrix(edge)
                data.append(coo.data)
                rows.append(coo.row + idx_out)
                cols.append(coo.col + idx_in)
    if not cols:
        csc = scipy.sparse.csc_matrix(([], ([], [])), shape = (shape_rows, shape_cols))
        return csc
    else:
        cols = np.concatenate(cols)
        rows = np.concatenate(rows)
        data = np.concatenate(data)
        csc = scipy.sparse.csc_matrix((data, (rows, cols)), shape = (shape_rows, shape_cols))
        return csc
