# Minimal makefile for Sphinx documentation
# TODO: refactor

# You can set these variables from the command line.
SPHINXOPTS    = -n
PAPER         =
SPHINXBUILD   = sphinx-build
SPHINXPROJ    = Finesse
SOURCEDIR     = source
BUILDDIR      = build
PKGDIR        = ../finesse/
LIBDIR        = ../finesse/SuiteSparse/lib/
SRCDIRS       = $(shell find ../finesse/ -type d)
SRCFILES      = $(shell find ../finesse/ -type f -name '*')

# internal
PAPEROPT_a4     = -D latex_paper_size=a4
PAPEROPT_letter = -D latex_paper_size=letter
ALLSPHINXOPTS   = -d $(BUILDDIR)/doctrees $(PAPEROPT_$(PAPER)) $(SPHINXOPTS)

# Put it first so that "make" without argument is like "make help".
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help Makefile

clean:
	-rm -rf $(BUILDDIR)/* ./html

autogendoc: $(PKGDIR) $(SRCDIRS) $(SRCFILES)
	bash ./autogen.sh

# Catch-all target: route all unknown targets to Sphinx using the new
# "make mode" option.  $(O) is meant as a shortcut for $(SPHINXOPTS).
#%: Makefile
#	$(MAKE) -C ../
#	LD_LIBRARY_PATH=$(LIBDIR) $(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

sourcecode:
	$(MAKE) -C ../

html: sourcecode autogendoc
	LD_LIBRARY_PATH=$(LIBDIR) $(SPHINXBUILD) -M html $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The HTML pages are in $(BUILDDIR)/html."

latex: sourcecode autogendoc
	LD_LIBRARY_PATH=$(LIBDIR) $(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The LaTeX files are in $(BUILDDIR)/latex."

latexpdf: sourcecode autogendoc
	LD_LIBRARY_PATH=$(LIBDIR) $(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	$(MAKE) -C $(BUILDDIR)/latex all-pdf

man: sourcecode autogendoc
	LD_LIBRARY_PATH=$(LIBDIR) $(SPHINXBUILD) -M man $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The manual pages are in $(BUILDDIR)/man"

# TODO: add more targets for different doc formats