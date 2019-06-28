#cython: cdivision=True

cdef class Constants:
    def __cinit__(self):
        self.consts.pi = 3.14159265358979323846
        self.consts.clight = 299792458
        self.consts.lambda0 = 1064e-9
        self.consts.epsilon = self.consts.lambda0 / (2.0 * self.consts.pi)
        self.consts.epsilon0_c = 1.0
        self.consts.unit_vacuum = 1.0

    @property
    def pi(self):
        return self.consts.pi

    @property
    def clight(self):
        return self.consts.clight

    @property
    def lambda0(self):
        return self.consts.lambda0

    @lambda0.setter
    def lambda0(self, double value):
        self.consts.lambda0 = value
        self.consts.epsilon = value / (2.0 * self.consts.pi)

    @property
    def epsilon(self):
        return self.consts.epsilon

    @property
    def epsilon0_c(self):
        return self.consts.epsilon0_c

    @property
    def unit_vacuum(self):
        return self.consts.unit_vacuum
