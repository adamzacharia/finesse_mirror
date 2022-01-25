.. include:: ../../defs.hrst
.. _installation-conda:

From Conda
----------

|Finesse| is available as a `Conda <https://conda.io/>`__ package on the conda-forge
`channel <https://anaconda.org/conda-forge/finesse>`__.

If you don't yet have Conda installed, it is recommended to use the minimalist Conda
distribution `Miniforge <https://github.com/conda-forge/miniforge>`__ which is
configured out of the box to use the conda-forge channel as the default (and only)
channel.

Once you have Conda, create a new environment to run |Finesse|:

.. code-block:: console

    $ conda create -n finesse

Activate the new environment with:

.. code-block:: console

    $ conda activate finesse

You should now see ``(finesse)`` before the prompt symbol in your console. Finally
install |Finesse| using one of the commands below:

.. code-block:: console

    (finesse) $ conda install -c conda-forge finesse  # If you use STANDARD Conda
    (finesse) $ conda install finesse  # If you use MINIFORGE or MAMBAFORGE

You can quickly verify |Finesse| is installed correctly by running:

.. code-block:: console

    (finesse) $ kat3 --version

If it lists the |Finesse| version, everything should be set up.
