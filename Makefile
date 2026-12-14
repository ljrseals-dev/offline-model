test:
	cd code && python -m pytest -q tests
book:
	mkdir -p build && pandoc chapters/*.md --toc --citeproc --bibliography=references.bib -o build/book.pdf --pdf-engine=xelatex
