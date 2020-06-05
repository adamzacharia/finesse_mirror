# Tests for making sure that ordering in katscript stays working

import finesse


def test_cav_order():
    # Shouldn't throw an error
    finesse.Model().parse(
        """
        l L0 P=1

        s s0 L0.p1 ITM.p1

        s CAV ITM.p2 ETM.p1 L=1

        m ITM R=0.99 T=0.01 Rc=-10
        m ETM R=0.99 T=0.01 Rc=10

        modes even 4

        cav FP ITM.p2.o
        """
    )
