import finesse

ifo = finesse.parse("""
l L0 P=1

s s2 L0.p1 ITM.p1 L=1

m ITM R=0.99 T=0.01

gauss gL0 L0.p1.o q=(-2+3j)
modes x 4

ccd refl_im ITM.p1.o xlim=3 ylim=3 npts=150 f=0
pcam refl_im_phase ITM.p1.o xlim=3 ylim=3 npts=150 f=0
pd refl_pd ITM.p1.o

xaxis &ITM.xbeta 0 400u 20 lin
""")

out = ifo.run()
out.plot()
