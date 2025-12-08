.. _history:

History
=======

Finesse beginnings (1997 - 2010)
--------------------------------

|Finesse| has been originally developed by Andreas Freise during his PhD at |GEO600|
(`Frequency domain interferometer simulation with higher-order spatial modes
<https://arxiv.org/abs/gr-qc/0309012>`_).
The idea for |Finesse| was first raised in 1997, when I (Andreas) was visiting the
Max-Planck-Institute for Quantum Optics in Garching, to assist Gerhard Heinzel with his
work on Dual Recycling at the 30 m prototype interferometer :cite:`Freise00`.  We were
using optical simulations which were rather slow and not very flexible. At the same time
Gerhard Heinzel had developed a linear circuit simulation 'LISO' that used a numerical
algorithm to solve the set of linear equations representing an electronic circuit. The
similarities of the two computational tasks and the outstanding performance of LISO lead
to the idea to use the same methods for an optical simulation. Gerhard Heinzel kindly
allowed me to copy the LISO source code which saved me much time and trouble in the
beginning.

In the following years |Finesse| was continually developed at the University in Hannover
within the GEO project :cite:`geo2010,geo_proposal`. |Finesse| has been frequently
utilised during the commissioning of |GEO600| :cite:`amaldi03_lueck,amaldi03_grote,phdFreise`.


Finesse 1 and 2 (2011 - to date)
--------------------------------

At the University of Birmingham Andreas started a new research group with a focus on
optical technology and interferometer design. Over the years many members of the
research group contributed to or used |Finesse| for their research. In particular,
PhD student Daniel Brown
became lead programmer and improved the code overall while adding several new features.
With his efforts |Finesse| reached version 1.0 and was made available as open source.
Charlotte Bond became a specialist in modelling higher-order optical modes and ensured
mirror surface maps or strange beam shapes implemented correctly in |Finesse|. Keiko
Kokeyama, Paul Fulda,  Ludovico Carbone and Anna Green have helped making |Finesse| a
useful tool for the Advanced LIGO commissioning team. Mengyao Wang and Rebecca Palmer
and Jan Harms helped Daniel with implementing radiation pressure effects and a full
quantum noise treatment in the two-photon formalism.

Pykat (2014 - to date)
----------------------


Modelling the complex gravitational wave detectors often involves an iterative sequence
of many tasks. From the beginning we have used scripting languages to prepare, run and
post-process |Finesse| simulations, for example using Octave and Matlab
(`<http://www.gwoptics.org/simtools/>`_). In 2014 we could see that Python would become
one of the most common and powerful scripting tools in gravitational wave research. We
therefore started to port our existing Matlab tools and scripts related to optical
modelling to Python. In addition, Daniel Brown wrote a new comprehensive Python wrapper
for running |Finesse|. These tools have been merged and then published as the open source
package Pykat (`<https://www.gwoptics.org/pykat/>`_) with contributions Philip Jones, Samuel
Rowlinson, Sean Leavey, Anna C.Green and Daniel Töyrä.
