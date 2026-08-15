Add a table-of-contents builder to docsmith.

Create docsmith/toc.py with a function table_of_contents(source) that returns a list with one entry per heading block of the page, in document order. Each entry is a (level, html) tuple: level is the heading level as an int, and html is that heading block rendered to HTML, for example (2, '<h2 id="getting-started">Getting <em>started</em></h2>'). Non-heading blocks contribute no entries, and a page with no headings returns an empty list.
