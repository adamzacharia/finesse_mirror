.. _history:

History
=======

Finesse 3 (2021 - to 2026)
--------------------------

Since releasing |Finesse| 3 in 2021 we focus on implementing most of the 
features of |Finesse| 2 and Pykat into |Finesse| 3 and verifying and validating 
the new results against those previous packages. This is a long and thankless 
period because of the many features that we had to re-implement and test. 
In 2025 we started to focus on the documentation, which was the main missing 
item before we could release the first full release of |Finesse| 3.

Finesse 3 alpha (2017 - to 2021)
--------------------------------

During the first 4 years |Finesse| 3 was developed from scratch to the first public alpha release. 
The vision for |Finesse| 3 was provided by Daniel Brown, who had been lead developer on |Finesse| 
2 and Pykat for several years. Daniel had a very clear idea about how a better |Finesse| 
should look like. In 2017 Andreas hired two new PhD students in Birmingham, Sam Rowlinson 
and Philip Jones, who were interested in developing part of a large scientific code base. 
Together we decided to take the risk to start a several-years long process to 
implementation Daniel's vision. Soon after Sean Leavey joined our team, bringing in
new ideas and interests that nicely complemented our existing plans.

Our initial research indicated that a combination of Python and Cython should 
fulfil our needs for an approachable and hackable code base which 
remains sufficiently fast. Only after several years we were able to confirm that our bet
on Python and Cython was a good one: Python had gained in popularity and was the language of 
choice in many scientific institutions. And the performance of Cython for time-critical
code could provide reasonable performance: the new code was slower than the pure C 
implementation but not significantly so.

During the initial development a few people contributed the key pieces of the new code:
Sam Rawlinson developed the new beam tracing, and made significant contributions to the
higher-order modes features, the integration with Cython, the code structure and design, 
and the Sphinx documentation. Philip Jones made key contributions to the quantum noise 
implementation, signal and noise features, the legacy parser, and the external 
Jupyter and Pygments extensions. Sean Leavey provided essential contributions to the new 
KatScript syntax, parser and command line interface, test suite, continuous 
integration tooling, the code structure and design, and the documentation. 

The alpha release of |Finesse| 3 in 2021 was the milestone that confirmed that our 
ideas and choices for |Finesse| 3 were working. We therefore decided to put all out energy 
in this new code, not developing |Finesse| 2 nor Pykat any further.

Finesse 1 and 2 (2011 - to 2023)
--------------------------------

At the University of Birmingham Andreas had started a new research group with a focus 
on optical technology and interferometer design. Over the years many members of the
research group contributed to or used |Finesse| for their research. In particular,
PhD student Daniel Brown became lead programmer and improved the code overall while 
adding several new features.
With Daniel's efforts |Finesse| reached version 1.0 and was made available as open source.
Charlotte Bond became a specialist in modelling higher-order optical modes and ensured
mirror surface maps or strange beam shapes implemented correctly in |Finesse|. Keiko
Kokeyama, Paul Fulda, Ludovico Carbone and Anna Green helped making |Finesse| a
useful tool for the Advanced LIGO commissioning team. Mengyao Wang, Rebecca Palmer
and Jan Harms helped Daniel with implementing radiation pressure effects and a full
quantum noise treatment in the two-photon formalism.

Pykat (2014 - to date)
----------------------

Modelling the complex gravitational wave detectors often involves an iterative sequence
of many tasks. From the beginning we have used scripting languages to prepare, run and
post-process |Finesse| simulations, for example using Octave and Matlab. 
In 2014 we could see that Python would become
one of the most common and powerful scripting tools in gravitational wave research. We
therefore started to port our existing Matlab tools and scripts related to optical
modelling to Python. In addition, Daniel Brown wrote a new comprehensive Python wrapper
for running |Finesse|. These tools have been merged and then published as the open source
package Pykat (`<https://git.ligo.org/finesse/pykat>`_) with contributions Philip Jones, Samuel
Rowlinson, Sean Leavey, Anna C.Green and Daniel Töyrä.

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


