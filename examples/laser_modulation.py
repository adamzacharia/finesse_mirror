"""
Tests a R=0.9 mirror with a laser amplitude being modulated by a signal
generator at 1Hz
"""
from finesse import Model
from finesse.components import Laser, Mirror, SignalGenerator
from finesse.detectors import PowerDetector
from finesse.frequency import SourceFrequency


ifo = Model()

ifo.fsig = SourceFrequency("audio", 1)  # [Hz]
ifo.homs.append('00')  # Use plane waves only

# Create componants
l1 = Laser('l1')
sgen = SignalGenerator('sgen')
m1 = Mirror('m1', R=0.9, T=0.1)
pd = PowerDetector('refl', m1.n2.o)

# add to model
ifo.add(l1)
ifo.add(m1)
ifo.add(pd)
ifo.add(sgen)

# Model
#           |Mirror
# Laser ----|----------- D PowerDetector
#  |        |
# Sig

ifo.connect(l1.n1, m1.n1)
ifo.connect(sgen.p1, l1.amp_sig)

carrier, signal = ifo.build()

with carrier, signal:
    # Solve the carrier fields
    out = carrier.run()

    # Then solve the audio sidebands
    sigout = signal.run(carrier, fill_rhs=False, zero_rhs=False) # use a manual RHS vector

print("Carrier:")
print(out)
print("\nSignal:")
print(sigout)
