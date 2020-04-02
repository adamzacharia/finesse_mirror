.. _testing:

=========================
Running and writing tests
=========================

Here we will describe the procedure for writing and running tests.

.. todo:: Finish documenting the procedure for running and writing tests.

Writing unit tests
==================

Which should I write tests for: concrete classes or parents?
------------------------------------------------------------

There is a somewhat "philosophical" choice to make when it comes to unit testing of classes that
inherit behaviour from other classes. A regular example in Finesse 3 is components, which ultimately
descend from :class:`~finesse.element.ModelElement` which requires the `name` parameter.
:class:`~finesse.components.beamsplitter.Beamsplitter` and
:class:`~finesse.components.mirror.Mirror` descend from :class:`~finesse.element.ModelElement` via
:class:`~finesse.components.general.Surface`. Do we test :class:`~finesse.element.ModelElement`'s
`name` getter and setter directly (perhaps via a `mock object
<https://en.wikipedia.org/wiki/Mock_object>`__, if abstract) or test every component's getter and
setter individually? Do we test :class:`~finesse.components.general.Surface` for the parameters it
provides to :class:`~finesse.components.beamsplitter.Beamsplitter` and
:class:`~finesse.components.mirror.Mirror` (e.g. `R`, `T` and `L`)?

The answer to this question in most cases is to **test the concrete classes directly**. This results
in many duplicate tests however it ensures that any overridden behaviour in child classes is
properly tested. This also ensures that the classes used by end users are the ones being directly
tested. An antidote to code duplication in such tests is to use pytest `fixtures
<https://docs.pytest.org/en/latest/fixture.html>`__. Individual tests where this guidance is broken
should ideally explain why in the docstring.
