""""""
from finesse.cymath.sparsemath import CSRMatrix
from scipy.sparse import random
import numpy as np


def test_sparse_csr_multiply():
    # These should be numerically exact...
    for i in range(1000):
        N = np.random.randint(1, 30)
        M = np.random.randint(1, 30)
        A = random(M, N, dtype=complex, density=0.25).todense()
        x = np.random.randint(-100, 100, size=N)
        csr = CSRMatrix(A)
        assert np.max(abs(csr.multiply(x) - (A @ np.atleast_2d(x).T).T)) == 0


def test_sparse_csr_vector_matrix_vector():
    # These should be numerically exact...
    for i in range(1000):
        N = np.random.randint(1, 30)
        M = np.random.randint(1, 30)
        A = random(M, N, dtype=complex, density=0.2).todense()
        x = np.random.randint(-100, 100, size=N)
        y = np.random.randint(-100, 100, size=M)
        csr = CSRMatrix(A)
        assert (
            np.max(
                abs(csr.zcsrgecmv(x, y) - np.atleast_2d(y) @ (A @ np.atleast_2d(x).T))
            )
            == 0
        )
