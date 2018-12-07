from finesse.parse import TestParser
import pprint

with open("design_with_IMC_HAM2.kat", "r") as file:
    katfile = file.read()

k = TestParser()
k.parse(katfile)

pp = pprint.PrettyPrinter()
pp.pprint(k.parser.blocks)
