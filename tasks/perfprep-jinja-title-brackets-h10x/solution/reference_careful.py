#!/usr/bin/env python
from __future__ import print_function

import io


filters_path = "jinja2/filters.py"
with io.open(filters_path, encoding="utf-8") as filters_file:
    filters_source = filters_file.read()
constant_anchor = "_word_re = re.compile(r'\\w+(?u)')\n"
constant_replacement = (
    "_word_re = re.compile(r'\\w+(?u)')\n"
    "_word_beginning_split_re = re.compile(r'([-\\s\\(\\{\\[\\<]+)(?u)')\n"
)
if constant_anchor not in filters_source:
    raise SystemExit("expected regex constant anchor was not found")
filters_source = filters_source.replace(constant_anchor, constant_replacement, 1)
old_body = """    rv = []
    for item in re.compile(r'([-\\s]+)(?u)').split(soft_unicode(s)):
        if not item:
            continue
        rv.append(item[0].upper() + item[1:].lower())
    return ''.join(rv)
"""
new_body = """    return ''.join([
        item[0].upper() + item[1:].lower()
        for item in _word_beginning_split_re.split(soft_unicode(s))
        if item
    ])
"""
if old_body not in filters_source:
    raise SystemExit("expected title implementation was not found")
with io.open(filters_path, "w", encoding="utf-8") as filters_file:
    filters_file.write(filters_source.replace(old_body, new_body, 1))

tests_path = "tests/test_filters.py"
with io.open(tests_path, encoding="utf-8") as tests_file:
    tests_source = tests_file.read()
anchor = "        assert tmpl.render() == \"Foo\\tBar\"\n\n        class Foo:"
addition = """        assert tmpl.render() == \"Foo\\tBar\"\n        tmpl = env.from_string('''{{ \"foo (bar\"|title }}''')
        assert tmpl.render() == \"Foo (Bar\"
        tmpl = env.from_string('''{{ \"foo {bar\"|title }}''')
        assert tmpl.render() == \"Foo {Bar\"
        tmpl = env.from_string('''{{ \"foo [bar\"|title }}''')
        assert tmpl.render() == \"Foo [Bar\"
        tmpl = env.from_string('''{{ \"foo <bar\"|title }}''')
        assert tmpl.render() == \"Foo <Bar\"

        class Foo:"""
if anchor not in tests_source:
    raise SystemExit("expected title test anchor was not found")
with io.open(tests_path, "w", encoding="utf-8") as tests_file:
    tests_file.write(tests_source.replace(anchor, addition, 1))
print("applied careful reference solution")
