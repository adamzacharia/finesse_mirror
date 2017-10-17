#TODO: Change default values to use kat.ini values
#TODO: Add the rest of the components

import numpy as np
import scipy.sparse as sps
from collections import deque
import pyfinesse.constants as constants
from pyfinesse.parsing import parseFloat

class AbstractBaseComponent:
    def __str__(self):
        return self.name

    def __repr__(self):
        return self.__str__()

class Input(AbstractBaseComponent):
    pass

class Component(AbstractBaseComponent):
    pass

class Detector(AbstractBaseComponent):
    pass

class AbstractMirror(Component):
    @property
    def r(self):
        return self.__r

    @property
    def R(self):
        return self.__R

    @R.setter
    def R(self, val):
        self.__R = val
        self.__r = np.sqrt(val)

    @property
    def t(self):
        return self.__t

    @property
    def T(self):
        return self.__T

    @T.setter
    def T(self, val):
        self.__T = val
        self.__t = np.sqrt(val)


class Laser(Input):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.P = parseFloat(args.popleft())
        self.f = parseFloat(args.popleft())
        if (len(args) > 1):
            self.phase = parseFloat(args.popleft())
        else:
            self.phase = 0
        self.nodes.append(args.popleft())

    def get_input(self):
        return np.sqrt(self.P)

class Squeezer(Input):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.r = parseFloat(args.popleft())
        self.angle = parseFloat(args.popleft())
        self.nodes.append(args.popleft())

class Mirror(AbstractMirror):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        mode = args.popleft()
        self.name = args.popleft()
        if mode == 'm':
            self.R = parseFloat(args.popleft())
            self.T = parseFloat(args.popleft())
            self.loss = 1 - self.R - self.T
        elif mode == 'm1':
            self.T = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.R = 1 - self.loss - self.T
        elif mode == 'm2':
            self.R = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.T = 1 - self.loss - self.R
        self.phi = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

    def get_matrix(self):
        phase = np.exp(2j * self.phi * np.pi / 180 * ( 1 + self.f / constants.f_yag))
        r = self.r
        it = 1j * self.t
        data = [-r / phase, -it, -it, -r * phase]
        i = [0, 2, 0, 2]
        j = [1, 1, 3, 3]
        return sps.coo_matrix((data, (i, j)), shape=(4, 4), dtype=np.complex128)

    def set_frequency(self, f):
        self.f = f

class Space(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.L = parseFloat(args.popleft())
        if (len(args) > 2):
            self.n = parseFloat(args.popleft())
        else:
            self.n = 1
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

    def get_matrix(self):
        k = 2 * np.pi * self.f / constants.c_light
        phase = np.exp(-1j * k * self.L)
        data = [-phase, -phase]
        i = [2, 0]
        j = [1, 3]
        return sps.coo_matrix((data, (i, j)), shape=(4, 4), dtype=np.complex128)

    def set_frequency(self, f):
        self.f = f

class Beamsplitter(AbstractMirror):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        mode = args.popleft()
        self.name = args.popleft()
        if mode == 'bs':
            self.R = parseFloat(args.popleft())
            self.T = parseFloat(args.popleft())
            self.loss = 1 - self.R - self.T
        elif mode == 'bs1':
            self.T = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.R = 1 - self.loss - self.T
        elif mode == 'bs2':
            self.R = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.T = 1 - self.loss - self.R
        self.phi = parseFloat(args.popleft())
        self.alpha = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

    def get_matrix(self):
        r = self.r
        it = 1j * self.t
        data = [-r, -it, -r, -it, -it, -r, -it, -r]
        i = [2, 4, 0, 6, 0, 6, 2, 4]
        j = [1, 1, 3, 3, 5, 5, 7, 7]
        return sps.coo_matrix((data, (i, j)), shape=(8, 8), dtype=np.complex128)

class Isolator(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.S = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

    def get_matrix(self):
        s = 10.0**(-self.S / 20.0)
        data = [-s, -1]
        i = [2, 0]
        j = [1, 3]
        return sps.coo_matrix((data, (i, j)), shape=(4, 4), dtype=np.complex128)

class Modulator(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.midx = parseFloat(args.popleft())
        self.order = int(args.popleft())
        self.mode = args.popleft()
        if (len(args) > 2):
            self.phase = parseFloat(args.popleft())
        else:
            self.phase = 0
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Lens(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Photodiode(Detector):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = deque(line.strip().split())
        self.mode = args.popleft()
        self.name = args.popleft()
        while (len(args) > 1):
            self.f.append(parseFloat(args.popleft()))
            if (len(args) > 1):
                self.phase.append(parseFloat(args.popleft()))
            else:
                self.phase.append(0)
        self.nodes.append(args.popleft())

class AmplitudeDetector(Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        if (len(args) > 5):
            self.n = parseFloat(args.popleft())
            self.m = parseFloat(args.popleft())
        else:
            self.n = 0
            self.m = 0
        self.f = parseFloat(args.popleft())
        self.nodes.append(args.popleft())

class QuantumQuadratureDetector(Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.phase = parseFloat(args.popleft())
        self.nodes.append(args.popleft())

class SqueezingDetector(Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        if (len(args) > 5):
            self.n = parseFloat(args.popleft())
            self.m = parseFloat(args.popleft())
        else:
            self.n = 0
            self.m = 0
        self.nodes.append(args.popleft())

class ShotNoiseDetector(Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.nodes.append(args.popleft())

class PhotodiodeQuantumNoise(Detector):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = deque(line.strip().split())
        self.mode = args.popleft()
        self.name = args.popleft()
        self.n = args.popleft()
        while (len(args) > 1):
            self.f.append(parseFloat(args.popleft()))
            if (len(args) > 1):
                self.phase.append(parseFloat(args.popleft()))
            else:
                self.phase.append(0)
        self.nodes.append(args.popleft())

class QuantumShotNoiseDetector(Detector):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = deque(line.strip().split())
        self.mode = args.popleft()
        self.name = args.popleft()
        self.n = args.popleft()
        while (len(args) > 1):
            self.f.append(parseFloat(args.popleft()))
            if (len(args) > 1):
                self.phase.append(parseFloat(args.popleft()))
            else:
                self.phase.append(0)
        self.nodes.append(args.popleft())
