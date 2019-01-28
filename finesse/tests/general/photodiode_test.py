"""
Tests a R=1 mirror that is being oscillated with fsig and looking
at the generated audio sidebands.
"""
from finesse import Model
from finesse.components import Laser, Mirror, Photodiode
import numpy as np

ifo = Model()

ifo.fsig = 1
ifo.homs.append('00')

l1 = Laser('l1')
m1 = Mirror('m1', R=0.9, T=0.1)
pd = Photodiode('refl', 0.9)

ifo.add(l1)
ifo.add(m1)
ifo.add(pd)

ifo.connect(l1.n1, m1.n1)
ifo.connect(m1.n2, pd.p1)


carrier, signal = ifo.build()

with carrier, signal:
    # Solve the carrier fields
    #carrier.M().print_rhs()
    carrier.run()
    #carrier.M().print_rhs()
    
    signal.M().set_rhs(signal.field(ifo.l1.n1.o), 1)
    #signal.M().print_rhs()
    # Then solve the audio sidebands
    signal.run(carrier, fill_rhs=False, zero_rhs=False) # use a manual RHS vector
    #signal.M().print_rhs()
    #signal.print_matrix()
    

print("Carrier:")
print(carrier.out/np.sqrt(2))
print("\nSignal:")
print(signal.out/np.sqrt(2))