""""""
from finesse.cymath.sparsemath import CSRMatrix
from scipy.sparse import random
import numpy as np


def test_sparse_csr_multiply():
    for i in range(10000):
        N = np.random.randint(1, 30)
        M = np.random.randint(1, 30)
        A = random(M, N, dtype=complex, density=0.25).todense()
        x = np.random.randint(-100, 100, size=N)
        csr = CSRMatrix(A)
        assert np.max(abs(csr.multiply(x) - (A @ np.atleast_2d(x).T).T)) == 0
