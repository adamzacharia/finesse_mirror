import numbers
import weakref

from .freeze import canFreeze


@canFreeze
class SourceFrequency():
    """An object representation of a frequency input to the simulation, with a
    given name and value.
    """
    def __init__(self, name, f):
        """Constructs a new :class:`SourceFrequency` object with the
        specified values.

        Parameters
        ----------
        name : str
            Name of the frequency.

        f : float
            Value of the frequency in Hz.
        """
        self._unfreeze()
        self.__f = f
        self.name = name
        self._freeze()

    def __repr__(self):
        return f"<SourceFrequency('{self.name}', {self.f})"
        
    def __repr__(self):
        return f"<{self.__class__.__name__} (f={self.f:.g}) at { hex(id(self)) }>"
        
    def __str__(self):
        return f"SourceFrequency {self.name} @ {self.f}Hz"

    def __hash__(self):
        return hash((self.name, self.f))

    def __lt__(self, other):
        return self.f < other.f

    def __le__(self, other):
        return not self > other

    def __eq__(self, other):
        return self.f == other.f

    def __gt__(self, other):
        return self.f > other.f

    def __ge__(self, other):
        return not self < other

    def __add__(self, other):
        if isinstance(other, SourceFrequency):
            other = Frequency.from_source(other)
        return Frequency.from_source(self) + other

    def __sub__(self, other):
        if isinstance(other, SourceFrequency):
            other = Frequency.from_source(other)
        return Frequency.from_source(self) - other

    def __mul__(self, other):
        assert(isinstance(other, numbers.Number))
        return Frequency.from_source(self)*other

    def __rmul__(self, other):
        return self * other

    # def __truediv__(self, other):
    #     assert(isinstance(other, numbers.Number))
    #     return Frequency(f"({self.name})/other", sources=[self])

    def __neg__(self):
        return self * -1

    @property
    def f(self):
        """The value of this frequency in Hz."""
        return self.__f

    @f.setter
    def f(self, value):
        self._unfreeze()
        self.__f = float(value)
        self._freeze()


class Frequency():
    """An object representation of a frequency "bin" with a specific index.

    The value of the frequency is calculated from the name of the
    frequency and any :class:`.SourceFrequency` objects present.
    """
    def __init__(self, name, order=0, sources=None, index=None, carrier=None, audio=False):
        """Constructs a new :class:`Frequency` object with the specified
        values.

        Parameters
        ----------
        name : str
            Name of the frequency.

        order : int, optional
            The order of the frequency, defaults to zero.

        sources : dict, optional
            Dictionary of frequencies this frequency has been calculated
            from, with :class:`.SourceFrequency` as the keys and `int`
            as the values.
        """
        self.__name = name
        self.__hash = hash(name)
        self.__order = order
        self.__sources = sources
        self.__index = index
        self.__carrier = weakref.ref(carrier) if carrier is not None else None
        self.__is_audio = audio
        self.__isTuned = False

    @classmethod
    def from_source(cls, source):
        """Constructs a new :class:`Frequency` object from a given
        source frequency.

        Parameters
        ----------
        source : :class:`SourceFrequency`
            The source frequency to create this frequency from.
        """
        return cls(source.name, sources={source: 1})

    @classmethod
    def modulation(cls, source, order):
        """Constructs a new :class:`Frequency` object with the given
        order from the given (source) frequency.

        Parameters
        ----------
        source : :class:`SourceFrequency` or :class:`Frequency`
            The source frequency to create this frequency from.
        """
        if isinstance(source, SourceFrequency):
            f = cls(source.name, sources={source: 1}, order=order)
        else:
            f = cls(source.name, sources=source.sources, order=order)
        return order * f

    def __repr__(self):
        return f"Frequency('{self.name}')"

    def __str__(self):
        return f"<{self.name} @ {self.f}Hz (Frequency)>"

    def __add__(self, other):
        s1 = self.sources
        if isinstance(other, SourceFrequency):
            s2 = {other: 1}
        else:
            s2 = other.sources
        sources = {key: s1.get(key, 0) + s2.get(key, 0)
                   for key in set(s1) | set(s2)}
        return Frequency(f"{self.name}+{other.name}", sources=sources)

    def __sub__(self, other):
        s1 = self.sources
        if isinstance(other, SourceFrequency):
            s2 = {other: 1}
        else:
            s2 = other.sources
        sources = {key: s1.get(key, 0) - s2.get(key, 0)
                   for key in set(s1) | set(s2)}
        return Frequency(f"{self.name}-{other.name}", sources=sources)

    def __mul__(self, other):
        assert(isinstance(other, numbers.Number))
        sources = {key: other * self.__sources[key] for key in self.__sources}
        return Frequency(f"{other}*({self.name})", sources=sources,
                         order=self.order)

    def __rmul__(self, other):
        return self * other

    # def __truediv__(self, other):
    #     assert(isinstance(other, numbers.Number))
    #     return Frequency(f"({self.name})/other", sources=self.__sources,
    #                      order=self.order)

    def __neg__(self):
        return self * -1

    def __eq__(self, other):
        return self.sources == other.sources

    def __hash__(self):
        return self.__hash

    @property
    def is_audio(self):
        """Is this an audio sideband frequency?"""
        return self.__is_audio

    @property
    def carrier(self):
        """The carrier frequency.

        :getter: Returns the carrier frequency if it exists, otherwise `None`
                 (read-only).
        :setter: Sets the carrier frequency.
        """
        return self.__carrier() if self.__carrier is not None else None

    @carrier.setter
    def carrier(self, value):
        self.__carrier = weakref.ref(value)

    @property
    def name(self):
        """Name of the frequency object.

        :getter: Returns the name of the frequency (read-only).
        """
        return self.__name

    @property
    def order(self):
        """Order of the frequency object.

        :getter: Returns the order of the frequency (read-only).
        :setter: Sets the order of the frequency.
        """
        return self.__order

    @order.setter
    def order(self, value):
        self.__order = value

    @property
    def index(self):
        """Index of the frequency object.

        :getter: Returns the index of the frequency (read-only).
        :setter: Sets the index of the frequency.
        """
        return self.__index

    @index.setter
    def index(self, value):
        self.__index = value

    @property
    def sources(self):
        """Set of :class:`SourceFrequency` objects that this frequency
        depends on.

        :getter: Returns the set of frequencies (read-only).
        """
        return self.__sources

    @property
    def f(self):
        """Calculate and return the actual value of this frequency in Hz."""
        return sum([f.f * n for (f, n) in self.__sources.items()])
