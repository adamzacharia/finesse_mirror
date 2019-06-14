import finesse
import matplotlib.pyplot as plt
import numpy as np
import h5py
    
from finesse import Model, Output
from finesse.components import Laser, Mirror, Photodiode
from scipy.signal import butter
from finesse.detectors import PowerDetector

finesse.plotting.style.use('default')

ifo = Model()
ifo.homs.append('00')

l1  = Laser('l1',  P=1)
m1  = Mirror('m1', T=0.5, R=0.5 )
pd1 = Photodiode('pd1')

ifo.connect(l1, m1)
ifo.connect(m1, pd1)

ifo.add( PowerDetector('Pt', m1.n2.o) )
ifo.add( PowerDetector('Pr', m1.n1.o) )

carrier = ifo.build()            
        
out1D = Output(ifo, 10)

with carrier:
    for i in range(10):
        carrier.run()
        out1D.update(i)
        
        
out2D = Output(ifo, (10,10))

with carrier:
    for i in range(10):
        for j in range(10): 
            carrier.run()
            out2D.update((i,j))
            
out3D = Output(ifo, (5,5,5))

with carrier:
    for i in range(5):
        for j in range(5): 
            for k in range(5): 
                carrier.run()
                out3D.update((i,j,k))
                
                
import matplotlib.pyplot as plt
import numpy as np

f_asd, asd = np.loadtxt('asd.txt')
f_tidal, h_tidal_c, h_diff_c = np.loadtxt('tidal_diff.txt')
f_pm, h_pm_c = np.loadtxt('pm.txt')

plt.close('all')
plt.plot(f_asd, asd, color='b', linewidth=2)
plt.plot(f_tidal, h_tidal_c,  color='g', linewidth=1)
plt.plot(f_tidal, h_diff_c, color='k', linewidth=1)
plt.plot(f_pm, h_pm_c, color='r', linewidth=1)
plt.xscale('log')
plt.yscale('log')
plt.xlabel('frequency (Hz)')
plt.ylabel('strain ($-\sqrt{\mathrm{Hz}}$)')
plt.xlim(1e1, 1e4)
plt.ylim(1e-24, 1e-21)
plt.grid()
plt.tight_layout()
plt.rcParams['figure.figsize'] = (10*5, 6*5)
plt.rcParams['figure.figsize'] = (0.4*8*1.9, 0.4*1.9*4*1.2)
plt.savefig('plot_spectrum.png')