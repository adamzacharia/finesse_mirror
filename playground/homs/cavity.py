import finesse

finesse.plotting.use("default")

model = finesse.parse("""
l L0 P=1

s s0 L0.p1 ITM.p1

m ITM R=0.99 T=0.01 Rc=inf
s CAV ITM.p2 ETM.p1 L=1
m ETM R=0.99 T=0.01 Rc=10

maxtem 4

gauss L0.p1.o q=(-0.4+2j)
cav FP ITM.p2.o ITM.p2.i

#xaxis &L0.f (-100M) 100M 1000 lin
xaxis &ETM.xbeta (-50u) 50u 200 lin

pd C ETM.p1.i
""")
ifo = model.model
ifo.select_modes("x")
ifo.add_all_ad(ifo.ETM.p1.i, f=ifo.L0.f.ref)

out = model.run()
out.plot(logy=True, figsize_scale=2)
