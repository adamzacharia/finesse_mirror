# You can set these variables from the command line.
SPHINXOPTS    = -n -j 8 -w sphinxlog
PAPER         =
SPHINXBUILD   = sphinx-build
SPHINXPROJ    = Finesse
SOURCEDIR     = source
BUILDDIR      = build
EXECDIR       = $(BUILDDIR)/jupyter_execute
RESLATE       = reslate
PKGDIR        = ../src/finesse/
SRCFILES      = $(shell find $(PKGDIR) -name "*.py" -o -name "*.pyx" -o -name "*.pxd" -o -name "*.c" -o -name "*.h")

# internal
PAPEROPT_a4     = -D latex_paper_size=a4
PAPEROPT_letter = -D latex_paper_size=letter
ALLSPHINXOPTS   = -d $(BUILDDIR)/doctrees $(PAPEROPT_$(PAPER)) $(SPHINXOPTS)

# prevents warnings about frozen modules clogging up the output
export PYDEVD_DISABLE_FILE_VALIDATION = 1

# make sure this is first so "make" = "make help"
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help clean apipages html latex latexpdf man epub text htmlfast htmlsingleproc

clean:
	-rm -f .apipages $(SOURCEDIR)/previous_versions.rst
	-rm -rf $(BUILDDIR)/* ./html
	-rm -rf $(SOURCEDIR)/api
	-rm -rf $(SOURCEDIR)/**/.ipynb_checkpoints

IPYNB_SRC = $(shell find $(SOURCEDIR) -name "*.ipynb" -not -path '*/.*')
IPYNB_TRG = $(subst $(SOURCEDIR),$(EXECDIR),$(IPYNB_SRC:.ipynb=.py))

ipynb2python: $(IPYNB_TRG)

$(EXECDIR)/%.py : $(SOURCEDIR)/%.ipynb
	jupyter-nbconvert --to=python --no-prompt --output-dir=$(dir $@) $<

html: ipynb2python $(SOURCEDIR)/previous_versions.rst
	$(SPHINXBUILD) -M html $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS) -t html
	@echo
	@echo "Build finished. The HTML pages are in $(BUILDDIR)/html."


# skipping the jupyter-sphinx extension saves a lot of time
# useful if only doing content (not code) edits
html_no_api_no_jupyter: export SKIP_JUPYTER = 1
html_no_api_no_jupyter: html_no_api_build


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


$(SOURCEDIR)/previous_versions.rst: ../CHANGELOG.rst scripts/previous_versions.py
	scripts/previous_versions.py -i ../CHANGELOG.rst -o $(SOURCEDIR)/previous_versions.rst
