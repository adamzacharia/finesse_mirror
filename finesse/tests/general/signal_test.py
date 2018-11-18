#import numpy as np
from finesse.model import Model
from finesse.components import Laser, Mirror

ifo = Model()

ifo.homs.append('00')

ifo.chain(
    Laser('l1', P=1),
    Mirror("m1", R=0.99, T=0.01)
)

ifo.fsig = 1

carrier, signal = ifo.build()

with carrier, signal:
    # Solve the carrier fields
    carrier.run()
    # Then solve the audio sidebands
    signal.run(carrier)
    
print(carrier.out)
print(len(signal.out))
print(signal.out)