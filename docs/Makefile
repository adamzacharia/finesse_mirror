# You can set these variables from the command line.
SPHINXOPTS    = -n
PAPER         =
SPHINXBUILD   = sphinx-build
SPHINXPROJ    = Finesse
SOURCEDIR     = source
BUILDDIR      = build
RESLATE       = reslate
PKGDIR        = ../src/finesse/
SRCDIRS       = $(shell find ../src/finesse/ -type d)
SRCFILES      = $(shell find ../src/finesse/ -type f -name '*')

# internal
PAPEROPT_a4     = -D latex_paper_size=a4
PAPEROPT_letter = -D latex_paper_size=letter
ALLSPHINXOPTS   = -d $(BUILDDIR)/doctrees $(PAPEROPT_$(PAPER)) $(SPHINXOPTS)

# make sure this is first so "make" = "make help"
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help clean html latex latexpdf man epub text

clean:
	-rm -rf $(BUILDDIR)/* ./html
	find $(SOURCEDIR)/api -type d -name "generated" -exec rm -r {} +

sourcecode:
	$(MAKE) -C ../

apipages:
	$(RESLATE) $(PKGDIR) -v

clean_apipages:
	$(RESLATE) --clean

html_build: sourcecode apipages
	$(SPHINXBUILD) -M html $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The HTML pages are in $(BUILDDIR)/html."

html: html_build clean_apipages

latex_build: sourcecode apipages
	$(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The LaTeX files are in $(BUILDDIR)/latex."

latex: latex_build clean_apipages

latexpdf_build: sourcecode apipages
	$(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The LaTeX files are in $(BUILDDIR)/latex."
	@echo "Running make on the LaTeX files in $(BUILDDIR)/latex..."
	$(MAKE) -C $(BUILDDIR)/latex all-pdf

latexpdf: latexpdf_build clean_apipages

man_build: sourcecode apipages
	$(SPHINXBUILD) -M man $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The manual pages are in $(BUILDDIR)/man."

man: man_build clean_apipages

epub_build: sourcecode apipages
	$(SPHINXBUILD) -M epub $(ALLSPHINXOPTS) $(BUILDDIR)/epub
	@echo
	@echo "Build finished. The epub file is in $(BUILDDIR)/epub."

epub: epub_build clean_apipages

text_build: sourcecode apipages
	$(SPHINXBUILD) -M text $(ALLSPHINXOPTS) $(BUILDDIR)/text
	@echo
	@echo "Build finished. The text files are in $(BUILDDIR)/text."

text: text_build clean_apipages
