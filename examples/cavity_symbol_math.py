# This example shows how you can use parameter references
# to make symbolic equations to compute some cavity parameters.
# You can use this 

import finesse
import math

kat = finesse.Kat()
kat.parse("""                 
m ITM R=0.99 T=0.01
s sCAV ITM.p2 ETM.p1 L=1
m ETM R=0.99 T=0.01
""")

ifo = kat.model # shortcut to model

# Define some math operations we'll need
sqrt    = lambda x: finesse.element.Operation(math.sqrt, x)
arcsin  = lambda x: finesse.element.Operation(math.asin, x)
pi      = finesse.element.Constant(math.pi, name='π')
light_c = finesse.element.Constant(299792458, name='c')

# now we do some calculations
L_rt    = ifo.ITM.T.ref + ifo.ETM.T.ref
L_cav   = ifo.spaces.sCAV.L.ref + ifo.spaces.sCAV.L.ref
FSR     = light_c/(2*L_cav) 
r1      = sqrt(ifo.ITM.R.ref)
r2      = sqrt(ifo.ETM.R.ref)
FWHM    = 2 * FSR / pi * arcsin((1-r1*r2)/(2*sqrt(r1*r2)))
Finesse = FSR/FWHM

print(f"Cavity length = {ifo.spaces.sCAV.L}")
print(f"""
L_rt  = {L_rt.eval()}
L_cav = {L_cav.eval()}
FSR   = {FSR.eval()}
FWHM  = {FWHM.eval()}
""")


ifo.spaces.sCAV.L = 2
print(f"Cavity length = {ifo.spaces.sCAV.L}")
print(f"""
L_rt  = {L_rt.eval()}
L_cav = {L_cav.eval()}
FSR   = {FSR.eval()}
FWHM  = {FWHM.eval()}
""")

print("Printing the FWHM")
print(FWHM)