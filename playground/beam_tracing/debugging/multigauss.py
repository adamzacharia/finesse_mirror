import finesse

finesse.LOGGER.setLevel("INFO")

model = finesse.parse("""
l i1 1 0 n1

s s0 0 n1 n1i
gauss g0 i1 n1 870.23867u -5

m m1 0.9 0.1 0 n1i n2
attr m1 Rc -6

gauss g1 m1 n2 800.23867u -5       #  w0   z

s s1 10 n2 n3
m m2 0.9 0.1 0 n3 n4
attr m2 Rc 6

maxtem 2
pd trans n4
phase 0

xaxis m1 phi lin -48.4 -48 400
""", True)
model.model.beam_trace_logging.trace_info = True

print(model.model.beam_trace())
