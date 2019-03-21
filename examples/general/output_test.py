import finesse
import matplotlib.pyplot as plt
import numpy as np
import h5py
    
from finesse import Model, Output
from finesse.components import Laser, Mirror, Photodiode, FilterZPK, SignalGenerator
from scipy.signal import butter
from finesse.detectors import PowerDetector

finesse.plotting.style.use('default')

ifo = Model()
ifo.homs.append('00')

l1 = Laser('l1',  P=1)
m1 = Mirror('m1', T=0.5, R=0.5 )

ifo.connect(l1, m1)

ifo.add( PowerDetector('Pt', m1.n2.o) )
ifo.add( PowerDetector('Pr', m1.n1.o) )

carrier = ifo.build()            
        
out1D = Output(carrier, 100)

with carrier:
    for i in range(10):
        carrier.run()
        out1D.update(i)
        
        
out2D = Output(carrier, (10,10))

with carrier:
    for i in range(10):
        for j in range(10): 
            carrier.run()
            out2D.update((i,j))
            
out3D = Output(carrier, (5,5,5))

with carrier:
    for i in range(5):
        for j in range(5): 
            for k in range(5): 
                carrier.run()
                out3D.update((i,j,k))