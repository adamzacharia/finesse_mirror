.. include:: ../defs.hrst
.. _installation:

Installation
============

For most users we recommend installing the **release version** of |Finesse| as this will
always be the most stable. Any bugs found in release versions can be debugged more
easily than in an arbitrary development version, so subsequent minor releases will
typically address these issues faster. If however you need some feature or bugfix
that's only available in the latest development version then you can install from
source.

Release version
---------------

|Finesse| 3 is still under active development. There is currently no stable release
version available, though there is an early alpha version available on `PyPI
<https://pypi.org/project/finesse/>`__. It will eventually also be available via Conda.

Via PyPI
~~~~~~~~

The PyPI version can be installed using a Python package manager such as `pip
<https://pip.pypa.io/en/stable/installing/>`__::

    pip install finesse

To later update your version of |Finesse|, you can run::

    pip install --upgrade finesse

Via Conda
~~~~~~~~~

.. todo:: Document installing Finesse Conda package once available

From source
-----------

.. see-also::

    If you want to contribute to the *development* of |Finesse| then you should rather
    read :ref:`dev_get_started`.

Follow the steps below for your operating system to install the bleeding edge version of
|Finesse|.

Via Conda
~~~~~~~~~

`Conda <https://docs.conda.io/en/>`__ is the free and open source package manager
included in the `Anaconda <https://www.anaconda.com/products/individual>`__ and
`Miniconda <https://docs.conda.io/en/latest/miniconda.html>`__ scientific computing
packages.

Regardless of platform, you need to first install the Conda package manager, either via
`Anaconda <https://www.anaconda.com/products/individual>`__ or `Miniconda
<https://docs.conda.io/en/latest/miniconda.html>`__.

Note that in these steps |Finesse| is installed in "editable" mode. This options means
that any changes to Python source code files in the local git copy (i.e. after pulling
the latest changes on master from the repository) will be reflected in the installed
version.

Linux / Mac OSX / WSL
*********************

1. Install ``gcc``. If you are on Debian/Ubuntu or similar, you can install via::

    apt-get install build-essential

   Or if you are on a Mac::

    xcode-select --install

2. Clone the repository `<https://git.ligo.org/finesse/finesse3>`_ via HTTPS::

    git clone https://git.ligo.org/finesse/finesse3

   Or via SSH::

    git clone git@git.ligo.org:finesse/finesse3.git

3. Change directory to your local copy of the |Finesse| repository::

    cd finesse3

4. Create a new Conda environment using the |Finesse| environment file::

    conda env create -n <name_of_environment> -f environment.yml

   where you should substitute ``<name_of_environment>`` for a suitable name of your
   choice, e.g: ``finesse3``.

5. The above step should install all necessary dependencies and build and install
   |Finesse|. Depending on your configuration, Conda may or may not activate your new
   environment automatically. If it did not, you can simply run::

    conda activate <name_of_environment>

   At this point you should see a ``(<name_of_environment>)`` at the start of your shell
   prompt, indicating that the environment is active.

Windows
*******

1. If you have not already done so, install `Git for Windows
   <https://gitforwindows.org/>`_. You can either use the tools this provides directly
   to clone the |Finesse| repository (see step 5 below) or add the path to your git
   executable to the Windows environment variables - details on how to do this are shown
   in the next step, but you can skip this if you intend to use the *git bash/gui here*
   feature(s) of Git for Windows.

2. (Optional) To be able to use git from the command line, and via an Anaconda Prompt,
   you need to add the path to your git executable (installed in the step above) to the
   Windows environment variables.

   Type "environment variables" into the Windows search bar and open the first result.
   Click the "Environment Variables..." button.

   In the new window that pops up, navigate to the lower panel (System Variables) and
   find the field named "Path". Click the "Edit" button with this field highlighted. You
   will now be presented with a window showing all the currently stored paths. Click the
   "New" button in this Window and add the following two paths separately::

    C:\Program Files\Git\bin\git.exe
    C:\Program Files\Git\cmd

   Note that these paths above are assuming that you did not change the default install
   location of Git for Windows in step 2.

3. Open an Anaconda Prompt using the Windows search bar.

4. Clone the repository `<https://git.ligo.org/finesse/finesse3>`_ via HTTPS::

    git clone https://git.ligo.org/finesse/finesse3

   Or via SSH::

    git clone git@git.ligo.org:finesse/finesse3.git

   Note that if you skipped step 3 then you will need to use *git bash here* or *git gui
   here* by right clicking in the File Explorer. If you select *git bash here* then you
   will be presented with a bash-like terminal in which you can run the git clone
   command above. Close this terminal after cloning the repository and return to your
   Anaconda Prompt.

5. Change directory to your local copy of the |Finesse| repository::

    cd finesse3

6. Create a new Conda environment using the |Finesse| **Windows** environment file::

    conda env create -n <name_of_environment> -f environment_win.yml

   where you should substitute ``<name_of_environment>`` for a suitable name of your
   choice, e.g: ``finesse3``.

7. The above step should install all necessary dependencies and build and install
   |Finesse|. Depending on your configuration, Conda may or may not activate your new
   environment automatically. If it did not, you can simply run::

    conda activate <name_of_environment>

   At this point you should see a ``(<name_of_environment>)`` at the start of your shell
   prompt, indicating that the environment is active.

If you encounter any issues here then refer to the troubleshooting guide below.

Keeping your development version up to date
-------------------------------------------

If you want to use all the new features of |Finesse| as they are developed then you will
need to pull changes from the repository as and when you need them. To do this, simply
run::

    git pull

when in any directory of your local copy of the |Finesse| repository. If the changes
include any modifications to (or additions / deletions of) ``.pyx`` / ``.pxd`` files
then you will need to re-build the Cython extensions. On Linux / MacOS this means
running ``make`` whereas on Windows it means executing ``make.bat``, both from the
|Finesse| top level git directory.

Troubleshooting installation from source on Windows
---------------------------------------------------

A number of different errors may occur when attempting to install |Finesse| from source
on Windows. The list below should be a comprehensive guide to addressing these issues.

- **I'm getting the following error during the compilation process for the Cython
  extensions:** ``cannot find -lmsvcr140``.

Here are the steps to resolve this error:

1. Use the Windows search bar to find a ``vcruntime140.dll`` file. Open the folder
   location of this file and copy the file.
2. Paste this file to: ``C:\<ANACONDA_PATH>\envs\<ENV_NAME>\Library\mingw-w64\lib``
   where ``<ANACONDA_PATH>`` is the path to your Conda installation and ``<ENV_NAME>``
   is the name of your Conda environment that you are using for your |Finesse|
   installation.
3. If you still get this error after the steps above, then use the Windows search bar
   to find the file ``cygwinccompiler.py``. Open this file and edit the following lines,
   from this::

    elif int(msc_ver) >= 1900:
        # VS2015 / MSVC 14.0
        return ['msvcr140']

   to this::

    elif int(msc_ver) >= 1900:
        # VS2015/ MSVC 14.0
        return ['vcruntime140']
