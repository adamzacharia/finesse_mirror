from finesse import parse, BeamParam

model = parse("""
l L0 P=1
s s0 L0.p1 M1.p1 L=2.5
lens M1 f=-2.5
s s1 M1.p2 M2.p1 L=0.5
lens M2 f=0.5
s s2 M2.p2 M3.p1 L=1.0
lens M3 f=0.5
s s3 M3.p2 M4.p1 L=1.0
lens M4 f=0.01
""")
ifo = model.model

qstart = BeamParam(w0=1e-3, z=0)

tracex, tracey = ifo.beam_trace_path(qstart, ifo.L0.p1.o, ifo.M4.p2.o)
tracex.plot(lstop=10, npoints=250)
