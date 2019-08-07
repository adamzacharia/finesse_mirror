import numbers
import weakref

from finesse.element import ModelElement, model_parameter, Rebuild

@model_parameter('f', 0, Rebuild.PlaneWave & Rebuild.Frequencies)
class SourceFrequency(ModelElement):
    """
    An object representation of a frequency source in a model, with a given name and value.
    The frequency value of the source can be tuned or altered during a simulation run.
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
        super().__init__(name)
        
        self.f = f

    def __repr__(self): return f"<{self.__class__.__name__} {self.name} (f={self.f}) at { hex(id(self)) }>"
    def __str__(self):  return f"SourceFrequency {self.name} @ {self.f}Hz"


class Frequency(object):
    """An object representation of a frequency "bin" with a specific index.

    The value of the frequency is calculated from the name of the
    frequency and any :class:`.SourceFrequency` objects present.
    """
    def __init__(self, name, index=None, audio=False, audio_carrier=None, audio_order=0):
        """Constructs a new :class:`Frequency` object with the specified
        values.

        Parameters
        ----------
        name : str
            Name of the frequency.

        order : int, optional
            The order of the frequency, defaults to zero.
        """
        self.__name = name
        self.__index = index
        self.__is_audio = audio
        
        if audio:
            if audio_carrier is None:
                raise Exception("Audio frequency carrier must be specified")
            
            if audio_order not in (-1, 1):
                raise Exception("Audio frequency order must be -1 or +1")
        
            self.__order = audio_order
            self.__carrier = weakref.ref(audio_carrier)
        else:
            self.__order = None
            self.__carrier = None

    def __repr__(self):
        return f"<{self.__class__.__name__} {self.name} (f={self.f}) at { hex(id(self)) }>"

    def __str__(self):
        return f"<{self.name} @ {self.f}Hz (Frequency)>"

    @property
    def is_audio(self):
        """Is this an audio sideband frequency?"""
        return self.__is_audio

    @property
    def audio_carrier(self):
        """The carrier frequency.

        :getter: Returns the carrier frequency if it exists, otherwise `None` (read-only).
        """
        return self.__carrier() if self.__carrier is not None else None

    @property
    def name(self):
        """Name of the frequency object.

        :getter: Returns the name of the frequency (read-only).
        """
        return self.__name

    @property
    def audio_order(self):
        """Audio modulation order of this frequency.

        :getter: Returns the order of the frequency (read-only).
        """
        return self.__order

    @property
    def index(self):
        """Index of the frequency object.

        :getter: Returns the index of the frequency (read-only).
        """
        return self.__index
        
