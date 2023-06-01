.. include:: ../../defs.hrst
.. _installation-first:

First Install
=============

This section provides information on getting started with your first installation of |Finesse|. Although other installation methods are available, we recommend following this guide to set up your initial environment to avoid known issues (TODO: provide link to known issues).

Python Installation
-------------------

We recommend using Miniconda to install the Python ecosystem. We have created Conda packages to automate and easily install |Finesse| in one command.

From the section titles, pick the one that suits your condition.

(TODO: list options as links)

I am a Python user and have Anaconda/Conda installed already (Windows, OSX, or Linux)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you already use Conda on your system, then installation is very easy! You can proceed to installing |Finesse| and Jupyter with Conda (TODO: link).

I am a Python user and have my own environment already set up that I want to use
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you already have Python installed on your machine and you are using it regularly for other tasks, we still recommend you follow the instructions below to set up a new environment to avoid potential issues. Although installing |Finesse| within an existing environment is possible, the user takes the responsibility to sort out any conflicts that may occur.

For Windows users without Conda installed
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#. Download the Python 3.10 Miniconda installer for the website linked above.
#. Open the executable and follow the instructions on the screen. You can just use all default settings given by the installer.
#. Once Miniconda has been installed, search for "Anaconda Prompt" in the start menu (press the Windows key and type "Anaconda Prompt"). This will open a new command window which can run Conda and Python.
#. Type `conda info` and press enter. If the installation has been successful, you should see the information related to Conda on the screen. (TODO: screen of output)

Now move on to Installing Finesse and Jupyter with Conda (TODO: link).

For MacOS users without Conda installed
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#. Download and run the appropriate Python 3.10 Miniconda3 installer for your machine from the website linked above. For additional instructions, see here: https://conda.io/projects/conda/en/stable/user-guide/install/macos.html (TODO: screen)
#. Type `conda info` and you should see the information related to Conda on the screen.

The main Conda environment will be activated each time you open a new terminal and will be ready for you to use straight away. You can tell that the environment is activated by the fact that `(base)` should now appear before each line in the terminal. If you want to switch off the environment, simply type `source deactivate`.

Now move on the Installing Finesse and Jupyter with Conda (TODO: link).

For Linux users without Conda installed
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#. Download and run the appropriate Python 3.10 Miniconda3 installer for your machine from the website linked above. For additional instructions, see here: https://conda.io/projects/conda/en/stable/user-guide/install/linux.html (TODO: screen)
#. Type `conda info` and you should see the information related to Conda on the screen.

The main Conda environment will be activated each time you open a new terminal and will be ready for you to use straight away. You can tell that the environment is activated by the fact that `(base)` should now appear before each line in the terminal. If you want to switch off the environment, simply type `source deactivate`.

Installing Finesse and Jupyter with Conda
-----------------------------------------

For Linux and MacOS users
~~~~~~~~~~~~~~~~~~~~~~~~~

Open up a new Terminal window and use the following commands one after another:

Make sure Conda itself is up-to-date:
`conda update conda`

Create and activate a new environment for |Finesse|:
`conda create -n finesse`
`conda activate finesse`

Install the |Finesse| and Jupyter packages from conda-forge:
`conda install -c conda-forge finesse jupyter`

For Windows users
~~~~~~~~~~~~~~~~~

Open up a new Anaconda Prompt window and use the following commands one after another:

Make sure Conda itself is up-to-date:
`conda update conda`

Create and activate a new environment for |Finesse|:
`conda create -n finesse`
`conda activate finesse`

Install the |Finesse| and Jupyter packages using pip:
`pip install finesse jupyter`

Using Jupyter notebook to run Finesse
-------------------------------------

Using Jupyter notebook is a nice way to keep your technical notes with results. The Jupyter notebook should already have been installed on your computer in the last section.

To open Jupyter notebook, open a Terminal window (or Anaconda Prompt for Windows users), and type `jupyter notebook`. Windows users can also find it by searching for it in the start menu (press the Windows key and type "Jupyter Notebook").

The Jupyter notebook will be opened with your default browser. You can go to, or create, your preferred working folder. Press New and choose Python 3 to create a new notebook.
