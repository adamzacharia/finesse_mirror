# You can set these variables from the command line.
#SPHINXOPTS    = -n -j 8 -w sphinxlog
SPHINXOPTS    = -n -j 6 -w sphinxlog
PAPER         =
SPHINXBUILD   = sphinx-build
SPHINXAUTOBUILD   = sphinx-autobuild
SPHINXPROJ    = Finesse
SOURCEDIR     = source
BUILDDIR      = build
EXECDIR       = $(BUILDDIR)/jupyter_execute
RESLATE       = reslate
PKGDIR        = ../src/finesse
SRCFILES      = $(shell find $(PKGDIR) -name "*.py" -o -name "*.pyx" -o -name "*.pxd" -o -name "*.c" -o -name "*.h")
GENERATEDDIR  = $(SOURCEDIR)/generated
SCRIPTDIR     = ./scripts

# internal
PAPEROPT_a4     = -D latex_paper_size=a4
PAPEROPT_letter = -D latex_paper_size=letter
ALLSPHINXOPTS   = -d $(BUILDDIR)/doctrees $(PAPEROPT_$(PAPER)) $(SPHINXOPTS)

GENERATEDFILES_SRC = $(shell find $(SCRIPTDIR) -name "*.*.py")
GENERATEDFILES     = $(subst $(SCRIPTDIR),$(GENERATEDDIR),$(GENERATEDFILES_SRC:.py=))

PYTHON = python
IPYNB_SRC = $(shell find $(SOURCEDIR) -name "*.ipynb" -not -path '*/.*')
IPYNB = $(subst $(SOURCEDIR),$(EXECDIR),$(IPYNB_SRC:.ipynb=.py))

# prevents warnings about frozen modules clogging up the output
export PYDEVD_DISABLE_FILE_VALIDATION = 1

# make sure this is first so "make" = "make help"
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help clean html latex latexpdf man epub text htmlfast htmlsingleproc

clean: clean_generated_files
	-rm -rf $(SOURCEDIR)/**/.ipynb_checkpoints
	-rm -r $(BUILDDIR)

clean_build:
	-rm -r $(BUILDDIR)/html $(BUILDDIR)/pdflatex

clean_generated_files:
	-rm -r $(GENERATEDDIR)

ipynb2python: $(IPYNB)

$(EXECDIR)/%.py : $(SOURCEDIR)/%.ipynb
	jupyter-nbconvert --to=python --no-prompt --output-dir=$(dir $@) $<

html: ipynb2python $(GENERATEDFILES)
	$(SPHINXBUILD) -M html $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS) -t html
	@echo
	@echo "Build finished. The HTML pages are in $(BUILDDIR)/html."

autobuild: ipynb2python $(GENERATEDFILES)
	$(SPHINXAUTOBUILD) -M html $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS) -t html


# skipping the jupyter_sphinx extension saves a lot of time
# useful if only doing content (not code) edits
html_no_jupyter: export SKIP_JUPYTER = 1
html_no_jupyter: html

# skipping the finesse_sphinx extension prevents a memleak and saves some time
# but breaks among others the :kat:* references in the documentation.
html_no_finesse_sphinx: export SKIP_FINESSE_SPHINX = 1
html_no_finesse_sphinx: html


htmlsingleproc: ipynb2python
	$(SPHINXBUILD) -M html $(SOURCEDIR) $(BUILDDIR) $(sed "s/-j auto//g" <<< $(ALLSPHINXOPTS)) -t htmlsingleproc
	@echo
	@echo "Build finished. The HTML pages are in $(BUILDDIR)/html."

latex:
	$(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS) -t latex
	@echo
	@echo "Build finished. The LaTeX files are in $(BUILDDIR)/latex."

latexpdf:
	$(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS) -t latex
	@echo
	@echo "Build finished. The LaTeX files are in $(BUILDDIR)/latex."
	@echo "Running make on the LaTeX files in $(BUILDDIR)/latex..."
	$(MAKE) -C $(BUILDDIR)/latex all-pdf

man:
	$(SPHINXBUILD) -M man $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The manual pages are in $(BUILDDIR)/man."

epub:
	$(SPHINXBUILD) -M epub $(ALLSPHINXOPTS) $(BUILDDIR)/epub
	@echo
	@echo "Build finished. The epub file is in $(BUILDDIR)/epub."

text:
	$(SPHINXBUILD) -M text $(ALLSPHINXOPTS) $(BUILDDIR)/text
	@echo
	@echo "Build finished. The text files are in $(BUILDDIR)/text."

# Generated files
generated_files: $(GENERATEDFILES)

$(GENERATEDDIR)/% : $(SCRIPTDIR)/%.py | $(GENERATEDDIR)
	$(PYTHON) $< $@

$(GENERATEDDIR):
	mkdir -p $@
