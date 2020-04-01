# You can set these variables from the command line.
SPHINXOPTS    = -n
PAPER         =
SPHINXBUILD   = sphinx-build
SPHINXPROJ    = Finesse
SOURCEDIR     = source
BUILDDIR      = build
PKGDIR        = ../finesse/
SRCDIRS       = $(shell find ../finesse/ -type d)
SRCFILES      = $(shell find ../finesse/ -type f -name '*')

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

parserdocs: $(BUILDDIR)/autogen-syntax.rst

$(BUILDDIR)/autogen-syntax.rst: gen_parser_docs.py
	python $< $@

html: sourcecode parserdocs
	$(SPHINXBUILD) -M html $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The HTML pages are in $(BUILDDIR)/html."

latex: sourcecode parserdocs
	$(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The LaTeX files are in $(BUILDDIR)/latex."

latexpdf: sourcecode parserdocs
	$(SPHINXBUILD) -M latex $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The LaTeX files are in $(BUILDDIR)/latex."
	@echo "Running make on the LaTeX files in $(BUILDDIR)/latex..."
	$(MAKE) -C $(BUILDDIR)/latex all-pdf

man: sourcecode parserdocs
	$(SPHINXBUILD) -M man $(SOURCEDIR) $(BUILDDIR) $(ALLSPHINXOPTS)
	@echo
	@echo "Build finished. The manual pages are in $(BUILDDIR)/man."

epub: sourcecode parserdocs
	$(SPHINXBUILD) -M epub $(ALLSPHINXOPTS) $(BUILDDIR)/epub
	@echo
	@echo "Build finished. The epub file is in $(BUILDDIR)/epub."

text: sourcecode parserdocs
	$(SPHINXBUILD) -M text $(ALLSPHINXOPTS) $(BUILDDIR)/text
	@echo
	@echo "Build finished. The text files are in $(BUILDDIR)/text."

# TODO: add more targets for different doc formats
