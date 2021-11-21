import numpy as np
from copy import deepcopy


cdef rebuild_model_settings(d):
    s = ModelSettings()
    for k,v in d.items():
        setattr(s, k, v)
    return s


cdef class ModelSettings:
    def __init__(self):
        self.phase_config = PhaseConfig()
        self.homs_view = None

    def __reduce__(self):
        # This is all to get around that memoryviews can't be deepcopied
        d = {'homs_view': np.asarray(self.homs_view)}
        d.update(
            {
                _: deepcopy(getattr(self, _))
                for _ in dir(self) if not _.startswith('__') and _ not in d
            }
        )
        return rebuild_model_settings, (d,)


cdef class PhaseConfig:
    pass
