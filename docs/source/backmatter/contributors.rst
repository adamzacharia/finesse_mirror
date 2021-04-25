.. include:: /defs.hrst
.. _contributors:

About us
========

|Finesse| has been developed with the help of many people over more than 20 years. Thanks to everyone who has improved |Finesse| by contributing code, bug reports, documentation, training and support for students and input on the design, features, and the future development of the software.

Finesse 3
---------

In late 2017 Daniel Brown and Andreas Freise started the re-implementation of |Finesse|
in Python, with the idea to provide a modern and clean code base that makes further
developing and extending the software simpler, especially for external contributors. The
aim is to merge the established features and reliability of |Finesse| with a modular and
hackable object based design, and to add some cool new features in the process!

This process continued with a growing number of key contributors and we expect to
attract many more along the way:

Core Finesse 3 development:
^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. only:: html

  .. cssclass:: avatar
  .. figure:: /images/andreas.jpg

.. cssclass:: avatar-text
**Andreas Freise**, VU Amsterdam and Nikhef: project lead

.. only:: html

  .. cssclass:: avatar
  .. figure:: /images/daniel.jpg

.. cssclass:: avatar-text
**Daniel Brown**, University of Adelaide: project lead and programming lead


.. only:: html

  .. cssclass:: avatar
  .. figure:: /images/sam.jpg

.. cssclass:: avatar-text
**Samuel Rowlinson**, University of Birmingham: developer with key contributions to the beam tracing, higher-order modes features, integration with Cython, the code structure and design, and the sphinx documentation.


.. only:: html

  .. cssclass:: avatar
  .. figure:: /images/philip.jpg

.. cssclass:: avatar-text
**Philip Jones**, University of Birmingham: developer with key contributions to implementing quantum noise and signal and noise features, the legacy parser and ...

.. only:: html

  .. cssclass:: avatar
  .. figure:: /images/sean.jpg

.. cssclass:: avatar-text
**Sean Leavey**, Albert-Einstein-Institute Hannover: developer with key contributions to the parser, the new kat script syntax, test suite, continuous integration tooling, the code structure and design and ...


Contributors to the Finesse 3 development:
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* **Aaron Jones**, University of Western Australia: developer with key contributions to the test suite, documentation and ...
* **Mischa Sallé**, Nikhef
* **Jan Just Keijser**, Nikhef
* **Alexei Ciobanu**, ...
* **Lee McCuller**, ...
* ...

Testing, documenting and training
---------------------------------

That |Finesse| has remained as one of the main software packages in the field over many
years is to a large extend due to the efforts put into providing users with support and
training material, which is available via the main |Finesse| page
`<http://www.gwoptics.org/finesse/>`_.

Contributors to the |Finesse| training:

* Anna Green, University of Florida: LIGO training session, syntax reference and
  cheatsheet, |Finesse| workshops and ...
* Sean Leavey, AEI: |Finesse| workshop, |Finesse| manual, Ifosim logbook and ...
* Daniel Töyrä ...
* Charlotte Bond: |Finesse| notes and papers
* Daniel Brown and Andreas Freise: original |Finesse| manual and related papers,
  Finesse workshops and ...

Much of the physics behind the |Finesse| code has been compiled in the open access
Living Reviews article `Interferometer techniques for gravitational-wave detection
<https://link.springer.com/article/10.1007/s41114-016-0002-8>`_. We have described many
of the ideas that led to the current design of |Finesse| 3 in the the article `Pykat:
Python package for modelling precision optical interferometers
<https://www.sciencedirect.com/science/article/pii/S2352711020303265>`_.

We host a `logbook` sharing modelling work by the community
`<https://logbooks.ifosim.org/>`_. The logbook is powered by a `WordPress plugin
<https://alp.attackllama.com/>`_ by Sean Leavey and is maintained by Mischa Salle.
Logbooks are a common tool for recording progress in collaborative research projects, in
particular for large hardware projects such as gravitational wave detectors. Logbooks
record and preserve who did what when and thus over time create a searchable archive of
expert knowledge.

We also used the logbook to support one of our |Finesse| workshops
`<https://logbooks.ifosim.org/iucaa2019/>`_. You can see more examples of our in-person
teaching in workshops in our online tutorials on modelling laser interferometry
`<http://www.gwoptics.org/learn/>`_, composed by Daniel Töyrä.

Pykat (2014 - to date)
----------------------

Modelling the complex gravitational wave detectors often involves an iterative sequence
of many tasks. From the beginning we have used scripting languages to prepare, run and
post-process |Finesse| simulations, for example using Octave and Matlab
(`<http://www.gwoptics.org/simtools/>`_). In 2014 we could see that Python would become
one of the most common and powerful scripting tools in gravitational wave research. We
therefore started to port our existing Matlab tools and scripts related to optical
modelling to Python. In addition Daniel Brown wrote a new comprehensive Python wrapper
for running |Finesse|. These tools have been published as the open source package Pykat
(`<https://www.gwoptics.org/pykat/>`_) with contributions Philip Jones, Samuel
Rowlinson, Sean Leavey, Anna C.Green and Daniel Töyrä.

Finesse 1 and 2 (2011 - to date)
--------------------------------

At the University of Birmingham Andreas started a new research group with a focus on
optical technology and interferometer design. Over the years many members of the
research group contributed to or used |Finesse| for their research. There Daniel Brown
became lead programmer and improved the code overall while adding several new features.
With his efforts |Finesse| reached version 1.0 and was made available as open source.
Charlotte Bond became a specialist in modelling higher-order optical modes and ensured
mirror surface maps or strange beam shapes implemented correctly in |Finesse|. Keiko
Kokeyama, Paul Fulda,  Ludovico Carbone and Anna Green have helped making |Finesse| a
useful tool for the Advanced LIGO commissioning team. Mengyao Wang and Rebecca Palmer
and Jan Harms helped Daniel with implementing radiation pressure effects and a full
quantum noise treatment in the two-photon formalism.

Finesse beginnings (1997 - 2010)
----------------------------------

|Finesse| has been originally developed by Andreas Freise during his PhD at |GEO600|
(`Frequency domain interferometer simulation with higher-order spatial modes
<https://arxiv.org/abs/gr-qc/0309012>`_). Gerhard Heinzel greatly supported the original
development; he had the idea of using the LISO routines on interferometer problems and
he provided his code for that purpose. Roland Schilling spent hours with Andreas on the
phone discussing C and Fortran, or interferometers and optics. Ken Strain has been a
constant source of help and support during the initial years of development. Jerome
Degallaix has often helped with suggestions, examples and test results based on his code
OSCAR to further develop and test |Finesse|. Paul Cochrane has made a big difference
with his help on transforming the source code from its messy original form into a more
professional package, including a testsuite, an API documentation and above all a
readable source code.

In the early days of the |Finesse| development, when the software was not much more than
an idea, many people in the gravitational wave community have helped with feedback, bug
reports and encouragement. Some of them are Seiji Kawamura, Guido Müller, Simon
Chelkowski, Keita Kawabe, Osamu Miyakawa, Gabriele Vajente, Maddalena Mantovani,
Alexander Bunkowski, Rainer Künnemeyer, Uta Weiland, Michaela Malec, Oliver Jennrich,
James Mason, Julien Marque, Mirko Prijatelj, Jan Harms, Oliver Bock, Kentaro Somiya,
Antonio Chiummo, Holger Wittel, Hartmut Grote, Bryan Barr, Sabina Huttner, Haixing Miao,
Benjamin Jacobs, Stefan Ballmer, Nicolas Smith-Lefebvre, Daniel Shaddock and probably
many more not mentioned here.

Last but not least we would like to thank the |GEO600| group, especially Karsten
Danzmann and Benno Willke, who allowed Andreas to work on |Finesse| in parallel to his
experimental work on the GEO site. |Finesse| would not exist without their positive and
open attitude towards science.
