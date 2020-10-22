import finesse

finesse.plotting.init()

model = finesse.Model()
model.parse(
    """
l L0 P=1

s s0 L0.p1 ITM.p1

m ITM R=0.99 T=1-&ITM.R

xaxis ITM.R lin 0.01 0.99 1000

pd refl ITM.p1.o
pd trns ITM.p2.o
"""
)

out = model.run()

figures = out.plot()
