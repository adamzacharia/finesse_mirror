import sys
sys.path.append('../')
from finesse.components import Laser, Mirror, Modulator, Frequency
from finesse.model import Model

ifo = Model()

ifo.homs.append('00')
#ifo.homs.append('00')

l1 = Laser('l1', 1, 0)
mod = Modulator("mod", 10, 0.6, 1, "am")
m1 = Mirror("m1", R=0.9, T=0.1)
m2 = Mirror("m2", R=1,   T=0)

ifo.add(l1)
ifo.add(mod)
ifo.add(m1)
ifo.add(m2)

ifo.connect(l1, 1, mod, 1)
ifo.connect(mod, 2, m1, 1)
ifo.connect(m1, 2, m2, 1)

ifo.build()

print("Frequencies present:")
for name, freq in ifo.frequencies.items():
    print("{}: {}Hz, order {}".format(name, freq.f, freq.order))

#print("\nRHS:")
#print(ifo._M.rhs_view)
#ifo.printMatrix()

out = ifo.step()

print("\nCMatrix:")
print(out)

from pykat import finesse

kat = finesse.kat()
kat.verbose = False
kat.parse("""
    l laser 1 0 nlaser
    s s0 0 nlaser nmod1
    mod mod 10 0.6 1 am nmod1 nmod2
    s s1 0 nmod2 ncavin
    m m1 0.9 0.1 0 ncavin ncav1
    s s2 0 ncav1 ncav2
    m m2 1 0 0 ncav2 ncavout
    ad adlaser 0 nlaser
    ad adlaser* 0 nlaser*
    ad admod1 0 nmod1
    ad admod1* 0 nmod1*
    ad admod2 0 nmod2
    ad admod2* 0 nmod2*
    ad adcavin 0 ncavin
    ad adcavin* 0 ncavin*
    ad adcav1 0 ncav1
    ad adcav1* 0 ncav1*
    ad adcav2 0 ncav2
    ad adcav2* 0 ncav2*
    ad adcavout 0 ncavout
    ad adcavout* 0 ncavout*
    ad adtest 20 nlaser
    xaxis laser f lin 0 0 1
    yaxis lin abs:deg
    frequency
""")

out = kat.run()
out = out["adlaser*","adlaser", "admod1*","admod1", "admod2","admod2*",
"adcavin","adcavin*", "adcav1","adcav1*", "adcav2","adcav2*", "adcavout",
"adcavout*"][:,0]
tol = 1e-10
out.real[abs(out.real) < tol] = 0.0
out.imag[abs(out.imag) < tol] = 0.0
print("\nFinesse:")
print(out)
