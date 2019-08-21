import matplotlib.pyplot as plt

CODE = """
l L0 1 0 n0
s s1 0 n0 nITM1
m ITM 0.99 0.01 0 nITM1 nITM2

attr ITM Rc -10

maxtem 1
gauss* gL0 L0 n0 -0.6 2.0

attr ITM xbeta 1u
#xaxis ITM xbeta lin 1u 100u 100

ad ad00 0 0 0 nITM1
ad ad10 1 0 0 nITM1
#ad ad20 2 0 0 nITM1
#ad ad30 3 0 0 nITM1
#ad ad40 4 0 0 nITM1
noxaxis
"""

def finesse2():
    import pykat

    model = pykat.finesse.kat()
    model.verbose = False
    model.parse(CODE)
    model.parse("""
    #yaxis log abs
    trace 40
    """)
    out = model.run()
    #out.plot(filename="homdebug_sm_f2.png", show=False)
    print(out.stdout)
    return out

def finesse3():
    import finesse
    from finesse.utilities.xaxis import xaxis, noxaxis

    finesse.LOGGER.setLevel("INFO")

    ifo = finesse.parse(CODE)
    ifo.ITM.select_loggable_knm_matrices("K11",
        couplings=[(0,0,1,0), (1,0,0,0)]
    )
    ifo.elements['s1'].select_loggable_knm_matrices([])

    out = ifo.run()

    #fig = plt.figure()
    #for det in ifo.detectors:
    #    plt.semilogy(out.x1, abs(out[det.name]), label=f"HG{det.n}{det.m}")

    #plt.xlim(1e-6, 100e-6)
    #plt.legend()
    #plt.savefig("homdebug_sm_f3.png")

    return out

outf2 = finesse2()
outf3 = finesse3()

def rel_err(x, y):
    return abs((x - y)/y)

#fig = plt.figure()
#plt.plot(outf3.x1, rel_err(abs(outf2["ad00"])[:-1], abs(outf3["ad00"])), label="HG00 error")
#plt.plot(outf3.x1, rel_err(abs(outf2["ad10"])[:-1], abs(outf3["ad10"])), label="HG10 error")
#plt.plot(outf3.x1, rel_err(abs(outf2["ad20"])[:-1], abs(outf3["ad20"])), label="HG20 error")
#plt.plot(outf3.x1, rel_err(abs(outf2["ad30"])[:-1], abs(outf3["ad30"])), label="HG30 error")
#plt.plot(outf3.x1, rel_err(abs(outf2["ad40"])[:-1], abs(outf3["ad40"])), label="HG40 error")
#plt.xlabel("ITM xbeta [rad]")
#plt.ylabel("Relative error")
#plt.legend()

#plt.savefig("homdebug_sm_relerr.png")
