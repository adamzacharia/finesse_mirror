from finesse.parse import KatParser
import pprint

k = KatParser()
with open("design_with_IMC_HAM2.kat", "r") as file:
    katfile = file.read()

k.parse(katfile)

pp = pprint.PrettyPrinter()
pp.pprint(k.blocks)
