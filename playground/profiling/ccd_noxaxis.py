import finesse
from finesse.detectors import CCD

if __name__ == "__main__":
    from _profile import profile
else:
    from . import profile

model = finesse.Kat()
model.parse(
    """
l L0 P=1

s s2 L0.p1 ITM.p1 L=1

m ITM R=0.99 T=0.01

gauss gL0 L0.p1.o q=(-2+3j)
maxtem 2
"""
)
ifo = model.model

ifo.add(CCD("ccd", ifo.ITM.p1.o, 3, 3, 300, f=0))

profile("ccd_single.prof")
