"""Script to generate documentation for the commands, components, etc. supported by the parser.

Author: Sean Leavey
"""

import sys
from collections import defaultdict
from numpydoc.docscrape import ClassDoc
from finesse.parse import KatParser

PARSER = KatParser()
GRAMMAR = PARSER.parser._grammar

TOKEN_REPLACEMENTS = {
    "LPAREN": "(",
    "RPAREN": ")",
}

AVAILABLE_ANALYSES = {
    aname: aclass for aname, aclass in KatParser.analysis_constructors.items()
}

AVAILABLE_COMPONENTS = {
    cmpname: cmpclass
    for cmps in KatParser.component_constructors
    for cmpname, cmpclass in cmps.items()
}


def dedup(clsdict):
    """Generate a dict of classes as keys and lists of names as values."""
    dedup_cmds = defaultdict(list)

    for cmpname in sorted(clsdict):
        cmpclass = clsdict[cmpname]

        if cmpclass is None:
            continue

        dedup_cmds[cmpclass].append(cmpname)

    return dedup_cmds


if __name__ == "__main__":
    productions = defaultdict(list)

    for p in GRAMMAR.Productions:
        productions[p.name].append(p.prod)

    export_prods = []
    analysis_prods = []
    command_prods = []
    component_prods = []

    for instruction in productions["instruction"]:
        instype = instruction[0]

        if instype == "EXPORT":
            insdict = export_prods
        elif instype == "ANALYSIS":
            insdict = analysis_prods
        elif instype == "COMMAND":
            insdict = command_prods
        elif instype == "COMPONENT":
            insdict = component_prods
        else:
            continue

        insdict.append(list(instruction[1:]))

    with open(sys.argv[1], "w") as fobj:

        def print_ins(ins):
            for syntax in ins:
                syntaxstr = " ".join(syntax)
                fobj.write(f"\t{syntaxstr}\n")

        fobj.write("Exports::\n\n")
        print_ins(export_prods)
        fobj.write("\n")

        fobj.write("Analyses::\n\n")
        for aclass, analyses in dedup(AVAILABLE_ANALYSES).items():
            doc = ClassDoc(aclass)

            # Order identical analysis names by length then alphabetical.
            analyses = sorted(analyses, key=lambda cmp: (len(cmp), cmp))

            for syntax in analysis_prods:
                required_params = []
                optional_params = []

                for pname, ptype, pdoc in doc["Parameters"]:
                    if "optional" in ptype.lower():
                        optional_params.append(pname)
                    else:
                        required_params.append(pname)

                prods = list(syntax)

                for index, prod in enumerate(prods):
                    if prod in TOKEN_REPLACEMENTS:
                        prods[index] = TOKEN_REPLACEMENTS[prod]

                pstr_req = " ".join(required_params)
                pstr_opt = " ".join(optional_params)

                pstr_bits = []
                if pstr_req:
                    pstr_bits.append(pstr_req)
                if pstr_opt:
                    pstr_bits.append(f"[ {pstr_opt} ]")

                prods[prods.index("params")] = " ".join(pstr_bits)

                rest = " ".join(prods)
                a_choices = "|".join(analyses)
                fobj.write(f"\t{a_choices} {rest}\n")

        fobj.write("\n")

        fobj.write("Commands::\n\n")
        print_ins(command_prods)
        fobj.write("\n")

        fobj.write("Components:\n\n")
        for cmpclass, components in dedup(AVAILABLE_COMPONENTS).items():
            doc = ClassDoc(cmpclass)

            # Order identical component names by length then alphabetical.
            components = sorted(components, key=lambda cmp: (len(cmp), cmp))

            for syntax in component_prods:
                required_params = []
                optional_params = []

                for count, (pname, ptype, pdoc) in enumerate(doc["Parameters"]):
                    if count == 0 and pname == "name":
                        # Skip the first parameter if it's "name" because this is explicitly
                        # documented below.
                        continue
                    if "optional" in ptype.lower():
                        optional_params.append(pname)
                    else:
                        required_params.append(pname)

                prods = list(syntax)

                for index, prod in enumerate(prods):
                    if prod in TOKEN_REPLACEMENTS:
                        prods[index] = TOKEN_REPLACEMENTS[prod]

                if prods[0] == "STRING":
                    prods[0] = "name"

                pstr_req = " ".join(required_params)
                pstr_opt = " ".join(optional_params)

                pstr_bits = []
                if pstr_req:
                    pstr_bits.append(pstr_req)
                if pstr_opt:
                    pstr_bits.append(f"[ {pstr_opt} ]")

                prods[prods.index("params")] = " ".join(pstr_bits)

                rest = " ".join(prods)
                cmp_choices = "|".join(components)
                cls_path = f"{cmpclass.__module__}.{cmpclass.__name__}"
                fobj.write(f"\t:class:`{cmp_choices} <{cls_path}>` {rest}\n\n")

        fobj.write("\n")
