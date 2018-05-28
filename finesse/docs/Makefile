# Minimal makefile for Sphinx documentation
# TODO: refactor

# You can set these variables from the command line.
SPHINXOPTS    =
SPHINXBUILD   = sphinx-build
APIDOC 		  = sphinx-apidoc
SPHINXPROJ    = Finesse
SOURCEDIR     = source
BUILDDIR      = build
PKGDIR        = ../finesse/
LIBDIR        = ../finesse/SuiteSparse/lib/

# Put it first so that "make" without argument is like "make help".
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help Makefile

apidoc:
	@$(APIDOC) -M $(PKGDIR) -o $(SOURCEDIR)

clean:
	-rm -rf $(BUILDDIR)/* ./html

# Catch-all target: route all unknown targets to Sphinx using the new
# "make mode" option.  $(O) is meant as a shortcut for $(SPHINXOPTS).
%: Makefile
	$(MAKE) -C ../
	bash ./autogen.sh
	LD_LIBRARY_PATH=$(LIBDIR) $(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)