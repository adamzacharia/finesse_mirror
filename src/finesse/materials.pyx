cdef class Material:
    def __init__(self, alpha, nr, dndT, kappa, emiss, poisson, T):
        self.values.alpha   = alpha
        self.values.nr      = nr
        self.values.dndT    = dndT
        self.values.kappa   = kappa
        self.values.emiss   = emiss
        self.values.poisson = poisson
        self.values.T       = T

    @property
    def alpha(self):
        return self.values.alpha

    @property
    def nr(self):
        return self.values.nr

    @property
    def dndT(self):
        return self.values.dndT

    @property
    def kappa(self):
        return self.values.kappa

    @property
    def emiss(self):
        return self.values.emiss

    @property
    def poisson(self):
        return self.values.poisson

    @property
    def T(self):
        return self.values.T


FusedSilica = Material(
    5.5e-7, # coefficient of linear expansion
    1.45,   # refractive Index
    8.6E-6, # dn/dt
    1.38,   # Thermal Conductivity
    0.91,   # Emissivity
    0.17,   # Poisson ratio
    300,    # reference temperature
)
