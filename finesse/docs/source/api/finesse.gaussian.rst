============================================
``finesse.gaussian`` --- Gaussian beam tools
============================================

.. automodule:: finesse.gaussian

Overview
========
.. currentmodule:: finesse.gaussian
.. autoclass:: BeamParam

Properties
==========

.. autosummary::
    :toctree: generated/

    BeamParam.nr
    BeamParam.q
    BeamParam.w0
    BeamParam.wavelength
    BeamParam.z
    BeamParam.zr

Methods
=======

Constructing a beam parameter
-----------------------------

.. autosummary::
    :toctree: generated/

    BeamParam.__init__

Arbritary beam properties
-------------------------

.. autosummary::
    :toctree: generated/

    BeamParam.beamsize
    BeamParam.conjugate
    BeamParam.gouy

Mismatches and overlaps
-----------------------

.. autosummary::
    :toctree: generated/

    BeamParam.mismatch
    BeamParam.overlap
    BeamParam.overlap_contour
