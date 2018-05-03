from finesse.components import Laser, Mirror
from finesse.model import Model

ifo = Model()

ifo.homs.append('00')

l1 = Laser('l1', P=1)
m1 = Mirror("m1", R=0.9, T=0.1)
m2 = Mirror("m2", R=1,   T=0)

ifo.add(l1)
ifo.add(m1)
ifo.add(m2)

ifo.connect(l1, 1, m1, 1)
ifo.connect(m1, 2, m2, 1)

ifo.build()

#ifo.print_matrix()

out = ifo.step()

print("CMatrix:")
print(out)

# Importing finesse from pykat will get confusing
# as we have another library called finesse. Use
# pykat import

#from pykat import finesse

import pykat

kat = pykat.finesse.kat()
kat.verbose = False
kat.parse("""
    l laser 1 0 nlaser
    s s1 0 nlaser ncavin
    m m1 0.9 0.1 0 ncavin ncav1
    s s2 0 ncav1 ncav2
    m m2 1 0 0 ncav2 ncavout
    ad adlaser 0 nlaser
    ad adlaser* 0 nlaser*
    ad adcavin 0 ncavin
    ad adcavin* 0 ncavin*
    ad adcav1 0 ncav1
    ad adcav1* 0 ncav1*
    ad adcav2 0 ncav2
    ad adcav2* 0 ncav2*
    ad adcavout 0 ncavout
    ad adcavout* 0 ncavout*
    xaxis laser f lin 0 0 1
    yaxis lin abs:deg
""")

out = kat.run()
out = out["adlaser*","adlaser", "adcavin","adcavin*", "adcav1","adcav1*",
          "adcav2","adcav2*", "adcavout", "adcavout*"][:,0]
tol = 1e-10
out.real[abs(out.real) < tol] = 0.0
out.imag[abs(out.imag) < tol] = 0.0
print("\nFinesse:")
print(out)
