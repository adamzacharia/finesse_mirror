from finesse import Model
from finesse.components import Laser, Mirror, Photodiode, Filter, SignalGenerator
import pykat
import matplotlib.pyplot as plt
import numpy as np

pykat.init_pykat_plotting()

ifo = Model()
ifo.fsig = 10
ifo.homs.append('00')

l1 = Laser('l1',  P=1)
# Put a mirror in, no particular reason
m1 = Mirror("m1", R=0, T=1)
# Photodiode on transmission of mirror
pd = Photodiode('pd')

# Some filter to scale the feedback
F  = Filter('F', [], [], 1) 

# Signal generator we'll use to drive the laser amplitude modulation
sg = SignalGenerator('sg', 1, 0)

ifo.add(l1)
ifo.add(m1)
ifo.add(pd)
ifo.add(F)
ifo.add(sg)

ifo.connect(l1, m1)
ifo.connect(m1, pd)
ifo.connect(pd.p2, F.p1)
ifo.connect(sg.p1, l1.amp_sig)

ifo.connect(F.p2, l1.amp_sig)

carrier, signal = ifo.build()

G = np.logspace(-1, 2, 100)
plt.figure(figsize=(10,8))
with carrier, signal:
    # Solve the carrier fields
    carrier.run()
    for p in np.linspace(0, 90, 7):
        res = []
        
        for i in G:
            F.k = i * np.exp(1j*np.rad2deg(p))
            signal.run(carrier)
            E = signal.out[signal.field(ifo.pd.p2.o)] # Get photodiode output
            res.append(E)

        plt.subplot(211)
        plt.loglog(G, np.abs(res), label='%i deg' % p)
        plt.xlabel("Feedback gain")
        plt.ylabel('Photodiode output [V]')
        plt.subplot(212)
        plt.semilogx(G, np.angle(res, True), label='%i deg' % p)
        plt.xlabel("Feedback gain")
        plt.ylabel('Photodiode output phase [deg]')
        
print("done")
plt.legend()
plt.tight_layout()

plt.show()