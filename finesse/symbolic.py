import sympy

def apply_ABCD(Mabcd, q1, nr1, nr2):
    return nr2 * (Mabcd[0,0] * q1 / nr1 + Mabcd[0,1]) / (Mabcd[1,0] * q1 / nr1 + Mabcd[1,1])

def dot(A, B):
    return A.multiply(B)
