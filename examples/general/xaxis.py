import finesse
    
from finesse import Model
from finesse.components import Laser, Photodiode
from finesse.detectors import PowerDetector
from finesse.utilities.xaxis import xaxis, x2axis

finesse.LOGGER.setLevel("INFO")

ifo = Model()

l1 = Laser('l1', P=1)

ifo.add( l1 )
ifo.add( PowerDetector('P_pd', l1.n1.o) )

out1D = xaxis(l1.P, 0, 1, 5)
                
out2D = x2axis(l1.P, 0, 1, 5,
               l1.phase, 90, 180, 3)
