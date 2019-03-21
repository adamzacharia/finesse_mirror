"""
Contains a custom logger class for Finesse, with filtering by subsystem.
"""


from enum import Enum, unique, auto
import logging


@unique
class Subsystem(Enum):
    """Enum of subsystem identifiers, used for filtering logging output."""

    OPTICS = auto()
    """Optical components."""

    MECHANICS = auto()
    """Mechanical components."""

    ELECTRONICS = auto()
    """Electronic components."""


class FinesseLogger(logging.getLoggerClass()):
    """
    A wrapper around :class:`logging.Logger`, providing some convenience
    functions and non-leveled logging filters.

    .. note::
       :class:`.FinesseLogger` instances should not be created manually.
       :func:`.getLogger` should be used.
    """
    def __init__(self, name, logfile=None):
        """
        Construct a new :class:`.FinesseLogger`, with the specified parameters.

        Parameters
        ----------
        name : str
            The name of the :class:`.FinesseLogger` instance.

        logfile : str, optional
            The name of a file to record all logs in.
        """
        super().__init__(name)
        self.__subsystems = set()
        self.add_subsystem(None)

        # Create terminal handler
        c_handler = logging.StreamHandler()
        c_format = logging.Formatter('%(levelname)s: %(message)s')
        c_handler.setFormatter(c_format)
        self.addHandler(c_handler)

        self.logfile = logfile

    def info(self, msg, *args, subsystem=None, **kwargs):
        """
        Wrapper around :meth:`logging.Logger.info`, with optional filtering by
        subsystem.

        Parameters
        ----------
        msg : str
            The message to log.

        subsystem : :class:`.Subsystem`, optional
            The subsystem to record this log under.
        """
        if subsystem in self.subsystems:
            if subsystem is not None:
                msg = f"{subsystem.name}: {msg}"
            super().info(msg, *args, **kwargs)

    def debug(self, msg, *args, subsystem=None, **kwargs):
        """
        Wrapper around :meth:`logging.Logger.debug`, with optional filtering by
        subsystem.

        Parameters
        ----------
        msg : str
            The message to log.

        subsystem : :class:`.Subsystem`, optional
            The subsystem to record this log under.
        """
        if subsystem in self.subsystems:
            if subsystem is not None:
                msg = f"{subsystem.name}: {msg}"
            super().debug(msg, *args, **kwargs)

    def warning(self, msg, *args, subsystem=None, **kwargs):
        """
        Wrapper around :meth:`logging.Logger.warning`, with optional filtering
        by subsystem.

        Parameters
        ----------
        msg : str
            The message to log.

        subsystem : :class:`.Subsystem`, optional
            The subsystem to record this log under.
        """
        if subsystem in self.subsystems:
            if subsystem is not None:
                msg = f"{subsystem.name}: {msg}"
            super().warning(msg, *args, **kwargs)

    def error(self, msg, *args, subsystem=None, **kwargs):
        """
        Wrapper around :meth:`logging.Logger.error`, with optional filtering by
        subsystem.

        Parameters
        ----------
        msg : str
            The message to log.

        subsystem : :class:`.Subsystem`, optional
            The subsystem to record this log under.
        """
        if subsystem in self.subsystems:
            if subsystem is not None:
                msg = f"{subsystem.name}: {msg}"
            super().error(msg, *args, **kwargs)

    def critical(self, msg, *args, subsystem=None, **kwargs):
        """
        Wrapper around :meth:`logging.Logger.critical`, with optional filtering
        by subsystem.

        Parameters
        ----------
        msg : str
            The message to log.

        subsystem : :class:`.Subsystem`, optional
            The subsystem to record this log under.
        """
        if subsystem in self.subsystems:
            if subsystem is not None:
                msg = f"{subsystem.name}: {msg}"
            super().critical(msg, *args, **kwargs)

    @property
    def logfile(self):
        return self.__logfile

    @logfile.setter
    def logfile(self, logfile):
        self.__logfile = logfile
        if hasattr(self, "_file_handler"):
                self.removeHandler(self._file_handler)
        if logfile is None:
            return

        self._file_handler = logging.FileHandler(logfile)
        format = logging.Formatter('%(asctime)s %(levelname)s: %(message)s')
        self._file_handler.setFormatter(format)
        self.addHandler(self._file_handler)

    @property
    def subsystems(self):
        return self.__subsystems

    def add_subsystem(self, subsystem):
        """
        Add a :class:`.Subsystem` to this logger's output filter.

        Parameters
        ----------
        subsystem : :class:`.Subsystem` or list
            The subsystem or list of subsystems to add.
        """
        if hasattr(subsystem, "__iter__"):
            for s in subsystem:
                self.__subsystems.add(s)
        else:
            self.__subsystems.add(subsystem)

    def remove_subsystem(self, subsystem):
        """
        Remove a :class:`.Subsystem` from this logger's output filter.

        Parameters
        ----------
        subsystem : :class:`.Subsystem` or list
            The subsystem or list of subsystems to remove.
        """
        if hasattr(subsystem, "__iter__"):
            for s in subsystem:
                self.__subsystems.remove(s)
        else:
            self.__subsystems.remove(subsystem)

    def set_subsystems(self, subsystem):
        """
        Set the :class:`.Subsystem` s included in this logger's output
        filter.

        Parameters
        ----------
        subsystem : :class:`.Subsystem` or list
            The subsystem or list of subsystems to output.
        """
        self.__subsystems = set()
        self.add_subsystem(subsystem)


def getLogger(name):
    """
    Get a :class:`.FinesseLogger` from the global Logger manager.

    Parameters
    ----------
    name : str
        The name of the logger to get.

    Returns
    -------
    logger : :class:`.FinesseLogger`
        The retrieved :class:`.FinesseLogger`
    """
    logging.setLoggerClass(FinesseLogger)
    logger = logging.getLogger(name)
    logging.setLoggerClass(logging.Logger)
    return logger


logger = getLogger("Finesse")
"""Default global logger object for finesse."""

OPTICS = Subsystem.OPTICS
"""Alias to :attr:`.Subsystem.OPTICS`"""

MECHANICS = Subsystem.MECHANICS
"""Alias to :attr:`.Subsystem.MECHANICS`"""

ELECTRONICS = Subsystem.ELECTRONICS
"""Alias to :attr:`.Subsystem.ELECTRONICS`"""
